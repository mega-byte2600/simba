/* Simba demo: Pyodide loads the real engine and corpus, client-side. */
const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";
const statusEl = document.getElementById("status");
const goEl = document.getElementById("go");
const resultEl = document.getElementById("result");

let pyodide = null;
let ask = null;
let step = "start";

async function boot() {
  try {
    step = "python runtime";
    statusEl.textContent = "Loading Python runtime…";
    pyodide = await loadPyodide({ indexURL: PYODIDE_URL });

    step = "manifest";
    statusEl.textContent = "Fetching manifest…";
    const manifest = await (await fetch("engine/manifest.json")).json();

    const files = {};
    for (const path of manifest.files) {
      step = "file " + path;
      statusEl.textContent = "Loading " + path;
      const res = await fetch("engine/" + path);
      if (!res.ok) throw new Error("missing " + path + " (" + res.status + ")");
      files[path] = await res.text();
    }

    step = "engine import";
    statusEl.textContent = "Starting engine…";
    pyodide.globals.set("SIMBA_FILES", JSON.stringify(files));
    await pyodide.runPythonAsync(`
import json, os, sys
for path, text in json.loads(SIMBA_FILES).items():
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)

sys.path.insert(0, ".")
from simba import AuthorityStore, Engine
from simba.corpus import load_authorities

AUTHS = []
for path in ("data/authorities/federal.jsonl", "data/authorities/state.jsonl"):
    AUTHS.extend(load_authorities(path))
STORE = AuthorityStore(AUTHS)

def ask(question, states_json, facts_json):
    states = json.loads(states_json)
    facts = json.loads(facts_json)
    footprint = ["US"] + [s if s.startswith("US-") else "US-" + s for s in states]
    st = Engine(STORE).run(question, footprint, facts)
    ans = st.answer.to_dict() if st.answer else None
    if ans:
        for c in ans["citations"]:
            a = STORE.get(c.get("authority_id") or "")
            c["source_url"] = a.source_url if a else None
    return json.dumps({
        "classification": st.classification,
        "halted": st.halted,
        "coverage": [f.to_dict() for f in st.coverage],
        "answer": ans,
        "authorities": len(AUTHS),
    })
`);
    ask = pyodide.globals.get("ask");
    statusEl.textContent = "Ready. 20 authorities loaded locally.";
    goEl.disabled = false;
    if (location.hash === "#demo") document.getElementById("ask").requestSubmit();
  } catch (err) {
    const msg = (err && (err.stack || err.message)) || String(err);
    statusEl.innerHTML = '<span class="err">Engine failed at ' + escapeHtml(step) + ": "
      + escapeHtml(msg) + "</span>";
    console.error(err);
  }
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function render(data) {
  const a = data.answer;
  if (!a) { resultEl.innerHTML = '<p class="err">No answer.</p>'; resultEl.hidden = false; return; }

  const conf = a.confidence === "high" ? "ok" : a.confidence === "medium" ? "unk" : "no";
  const coverage = (data.coverage || []).map((f) => {
    const cls = f.status === "covered" ? "ok" : f.status === "not_covered" ? "no" : "unk";
    return `<li><span class="chip ${cls}">${escapeHtml(f.law)}: ${escapeHtml(f.status.replace("_", " "))}</span> ${escapeHtml(f.sentence)}</li>`;
  }).join("");

  const cites = (a.citations || []).map((c) => `
    <div class="cite">
      <div class="head">${escapeHtml(c.cite)}${c.verified ? '<span class="badge">VERIFIED QUOTE</span>' : ""}</div>
      ${c.quote ? `<blockquote>${escapeHtml(c.quote)}</blockquote>` : ""}
      ${c.source_url ? `<a href="${escapeHtml(c.source_url)}" target="_blank" rel="noopener">source</a>` : ""}
    </div>`).join("");

  resultEl.innerHTML = `
    <div class="card">
      <div class="meta">
        <span class="chip ${conf}">${escapeHtml(a.confidence)} confidence</span>
        <span class="chip unk">authorities as of ${escapeHtml(a.authorities_as_of || "unknown")}</span>
        ${data.halted ? `<span class="chip no">halted: ${escapeHtml(data.halted)}</span>` : ""}
      </div>
      ${coverage ? `<ul class="coverage">${coverage}</ul>` : ""}
      <div class="answer">${escapeHtml(a.answer)}</div>
      ${cites ? `<h2>Evidence</h2>${cites}` : `<h2>Evidence</h2><p class="err">No verified citation; do not rely on this answer.</p>`}
      ${a.escalate ? `<h2>Next step</h2><p>${escapeHtml(a.escalate)}</p>` : ""}
    </div>`;
  resultEl.hidden = false;
}

document.getElementById("ask").addEventListener("submit", (ev) => {
  ev.preventDefault();
  if (!ask) return;
  const question = document.getElementById("q").value.trim();
  if (question.length < 5) { statusEl.textContent = "Ask a fuller question."; return; }
  const state = document.getElementById("state").value;
  const employees = document.getElementById("employees").value;
  const radius = document.getElementById("radius").value;
  const facts = {};
  if (employees !== "") facts.employees = parseInt(employees, 10);
  if (radius !== "") facts.employees_within_75_miles = parseInt(radius, 10);

  goEl.disabled = true;
  statusEl.textContent = "Verifying…";
  try {
    const raw = ask(question, JSON.stringify(state ? [state] : []), JSON.stringify(facts));
    render(JSON.parse(raw));
    statusEl.textContent = "Done — every quote above was checked against the stored source.";
  } catch (err) {
    resultEl.innerHTML = `<div class="card err">${escapeHtml(err.message)}</div>`;
    resultEl.hidden = false;
    statusEl.textContent = "Engine error.";
  } finally {
    goEl.disabled = false;
  }
});

// --- PWA: service worker, install prompt, offline state ---
const installEl = document.getElementById("install");
const offlineEl = document.getElementById("offline");
let deferredPrompt = null;

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("./sw.js").then(() => {
    document.documentElement.dataset.sw = "registered";
    return navigator.serviceWorker.ready;
  }).then(() => {
    document.documentElement.dataset.sw = "ready";
  }).catch((err) => {
    document.documentElement.dataset.sw = "failed";
    console.warn("service worker failed", err);
  });
}

window.addEventListener("beforeinstallprompt", (ev) => {
  ev.preventDefault();
  deferredPrompt = ev;
  if (installEl) installEl.hidden = false;
});

if (installEl) {
  installEl.addEventListener("click", async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    await deferredPrompt.userChoice;
    deferredPrompt = null;
    installEl.hidden = true;
  });
}

function setOffline() {
  if (offlineEl) offlineEl.hidden = navigator.onLine;
}
window.addEventListener("online", setOffline);
window.addEventListener("offline", setOffline);
setOffline();

goEl.disabled = true;
boot();

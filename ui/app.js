/* Simba workspace: talks to the FastAPI service. No framework, no build step. */
const $ = (id) => document.getElementById(id);
const state = {
  base: sessionStorage.getItem("simba.base") || "http://127.0.0.1:8000",
  key: sessionStorage.getItem("simba.key") || "",
  lastTtva: null,
};

function headers(extra = {}) {
  const h = { "content-type": "application/json", ...extra };
  if (state.key) h.authorization = `Bearer ${state.key}`;
  return h;
}

async function api(path, opts = {}) {
  const res = await fetch(state.base.replace(/\/$/, "") + path, {
    ...opts, headers: headers(opts.headers || {}),
  });
  const text = await res.text();
  let body = null;
  try { body = text ? JSON.parse(text) : null; } catch (e) { body = { raw: text }; }
  if (!res.ok) {
    const detail = body && body.detail ? JSON.stringify(body.detail) : res.statusText;
    const err = new Error(`${res.status}: ${detail}`);
    err.status = res.status;
    throw err;
  }
  return body;
}

function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function setConn(text, ok = true) {
  $("conn").innerHTML = `<b>${ok ? "connected" : "offline"}</b> · ${esc(text)}`;
}

async function connect(quiet = false) {
  try {
    const health = await api("/health");
    const bits = [`v${health.version}`, `${health.authorities} authorities`];
    if (state.key) {
      const usage = await api("/v1/usage");
      bits.push(`${usage.usage.answer || 0} answers`);
    }
    setConn(bits.join(" · "));
    if (!quiet) $("setupMsg").textContent = "Connected.";
    $("setup").hidden = Boolean(state.key);
    await Promise.all([loadHistory(), loadUsage(), loadAudit()]);
    return true;
  } catch (err) {
    setConn(err.message, false);
    if (!quiet) $("setupMsg").textContent = err.message;
    $("setup").hidden = false;
    return false;
  }
}

function render(data, ttvaMs) {
  const a = data.answer;
  if (!a) return;
  const conf = a.confidence === "high" ? "ok" : a.confidence === "medium" ? "unk" : "no";
  const coverage = (data.coverage || []).map((f) => {
    const cls = f.status === "covered" ? "ok" : f.status === "not_covered" ? "no" : "unk";
    return `<li><span class="chip ${cls}">${esc(f.law)}: ${esc(f.status.replace("_", " "))}</span>${esc(f.sentence)}</li>`;
  }).join("");
  const cites = (a.citations || []).map((c) => `
    <div class="cite">
      <div class="head">${esc(c.cite)}${c.verified ? '<span class="badge">VERIFIED</span>' : ""}</div>
      ${c.quote ? `<blockquote>${esc(c.quote)}</blockquote>` : ""}
    </div>`).join("");

  $("result").innerHTML = `
    <div class="card">
      <div>
        <span class="chip ${conf}">${esc(a.confidence)} confidence</span>
        <span class="chip unk">as of ${esc(a.authorities_as_of || "?")}</span>
        ${data.halted ? `<span class="chip no">${esc(data.halted)}</span>` : ""}
        ${ttvaMs != null ? `<span class="ttva">${Math.round(ttvaMs)} ms to verified answer</span>` : ""}
        ${data.id ? `<span class="ttva">id ${esc(data.id)}</span>` : ""}
      </div>
      ${coverage ? `<ul class="coverage" style="margin-top:10px">${coverage}</ul>` : ""}
      <div class="answer" style="margin-top:10px">${esc(a.answer)}</div>
      ${cites ? `<h2>Evidence</h2>${cites}` : `<h2>Evidence</h2><p class="err">No verified citation; do not rely on this answer.</p>`}
      ${a.escalate ? `<h2>Next step</h2><p>${esc(a.escalate)}</p>` : ""}
    </div>`;
  $("result").hidden = false;
}

async function ask(questionOverride) {
  const question = (questionOverride || $("q").value).trim();
  if (question.length < 5) { $("status").textContent = "Ask a fuller question."; return; }
  const facts = {};
  const states = $("state").value ? [$("state").value] : [];
  if ($("employees").value !== "") facts.employees = Number($("employees").value);
  if ($("radius").value !== "") facts.employees_within_75_miles = Number($("radius").value);
  if ($("volume").value !== "") facts.gross_volume = Number($("volume").value);

  $("ask").disabled = true;
  $("status").textContent = "Verifying…";
  const started = performance.now();
  try {
    const data = await api("/v1/answers", {
      method: "POST",
      body: JSON.stringify({ question, states, facts }),
    });
    const ttva = performance.now() - started;
    state.lastTtva = ttva;
    render(data, ttva);
    document.documentElement.dataset.ttvaMs = String(Math.round(ttva));
    if (data.id) document.documentElement.dataset.answerId = data.id;
    $("status").textContent = "Done — quotes verified against the stored source.";
    await Promise.all([loadHistory(), loadUsage(), loadAudit()]);
  } catch (err) {
    $("status").innerHTML = `<span class="err">${esc(err.message)}</span>`;
    if (err.status === 401) { state.key = ""; sessionStorage.removeItem("simba.key"); $("setup").hidden = false; }
  } finally {
    $("ask").disabled = false;
    document.documentElement.dataset.e2e = "done";
  }
}

async function loadHistory() {
  if (!state.key) return;
  try {
    const data = await api("/v1/answers?limit=25");
    $("history").innerHTML = data.answers.map((a) => `
      <li data-id="${esc(a.id)}"><div class="q">${esc(a.question)}</div>
      <div class="d">${esc((a.created_at || "").replace("T", " "))}${a.halted ? " · " + esc(a.halted) : ""}</div></li>`).join("");
    $("historyMsg").textContent = data.answers.length ? "" : "No answers yet.";
    for (const li of $("history").querySelectorAll("li")) {
      li.addEventListener("click", () => openAnswer(li.dataset.id));
    }
  } catch (err) { $("historyMsg").textContent = err.message; }
}

async function openAnswer(id) {
  try {
    const a = await api(`/v1/answers/${id}`);
    render({ answer: a.answer, coverage: [], halted: a.halted, id: a.id }, null);
  } catch (err) { $("status").textContent = err.message; }
}

async function loadUsage() {
  if (!state.key) return;
  try {
    const data = await api("/v1/usage");
    const rows = Object.entries(data.usage).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${v}</td></tr>`).join("");
    $("usage").querySelector("tbody").innerHTML = rows || '<tr><td colspan="2" class="muted">No usage yet.</td></tr>';
  } catch (err) { /* surfaced by connect */ }
}

async function loadAudit() {
  if (!state.key) return;
  try {
    const data = await api("/v1/audit?limit=20");
    $("auditMsg").innerHTML = `chain ${data.chain_valid ? '<span class="chip ok">valid</span>' : '<span class="chip no">broken</span>'} · ${data.events.length} recent events`;
    $("audit").hidden = false;
    $("audit").textContent = data.events.map((e) =>
      `${e.created_at}  ${e.event}  ${e.actor}  ${e.chain_hash.slice(0, 12)}…`).join("\n");
  } catch (err) { $("auditMsg").textContent = err.message; }
}

// Tabs
for (const tab of document.querySelectorAll(".tabs button")) {
  tab.addEventListener("click", () => {
    for (const t of document.querySelectorAll(".tabs button")) t.setAttribute("aria-selected", String(t === tab));
    for (const name of ["history", "usage", "audit"]) {
      document.getElementById("tab-" + name).hidden = name !== tab.dataset.tab;
    }
  });
}

$("save").addEventListener("click", async () => {
  state.base = $("base").value.trim() || "http://127.0.0.1:8000";
  state.key = $("key").value.trim();
  sessionStorage.setItem("simba.base", state.base);
  sessionStorage.setItem("simba.key", state.key);
  await connect();
});
$("clear").addEventListener("click", () => {
  state.key = "";
  sessionStorage.removeItem("simba.key");
  $("key").value = "";
  $("setup").hidden = false;
  setConn("not connected", false);
});
$("ask").addEventListener("click", () => ask());
$("q").addEventListener("keydown", (ev) => {
  if ((ev.metaKey || ev.ctrlKey) && ev.key === "Enter") ask();
});

async function e2e() {
  if (!location.hash.startsWith("#e2e=")) return;
  try {
    const cfg = JSON.parse(decodeURIComponent(escape(atob(location.hash.slice(5)))));
    if (cfg.base) state.base = cfg.base;
    if (cfg.key) state.key = cfg.key;
    if (cfg.question) $("q").value = cfg.question;
    if (cfg.state) $("state").value = cfg.state;
    if (cfg.employees != null) $("employees").value = cfg.employees;
    await connect(true);
    await ask($("q").value);
  } catch (err) {
    document.documentElement.dataset.e2e = "error";
    $("status").textContent = err.message;
  }
}

$("base").value = state.base;
$("key").value = state.key;
if (state.key) connect(true); else { setConn("not connected", false); }
e2e();

"""Verify ELAB citations against free primary-law sources.

CFR  -> eCFR versioner API (XML full text, requires gzip)
USC  -> Cornell LII / uscode.house.gov (HTML presence check)
State codes -> marked unsupported (manual review) for now

Also checks that any `quote` attached to a citation appears verbatim in the
fetched source text. Nothing here proves a citation *supports* a proposition;
it proves the authority exists and the quote is not invented.

Usage:
  python3 -m bench.verify_citations            # all items
  python3 -m bench.verify_citations --limit 5
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import time
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

from .run import load_items
from .scorers import norm

HERE = Path(__file__).parent
CACHE = HERE / ".cache"
OUT = HERE / "results"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

CFR_RE = re.compile(r"(\d+)\s*C\.?\s*F\.?\s*R\.?\s*(?:§|sec(?:tion)?\.?)?\s*([0-9]+[a-z]?(?:\.[0-9]+[a-z]?)*)", re.I)
USC_RE = re.compile(r"(\d+)\s*U\.?\s*S\.?\s*C\.?\s*(?:§|sec(?:tion)?\.?)?\s*([\w\-]+)", re.I)
STATE_RE = re.compile(r"\b(Cal|N\.?Y|Tex|Ill|Wash|Or|Col|Mass|Nev|Fla|N\.?J)\b\.?", re.I)

AS_OF = "2026-12-01"  # eCFR point-in-time used for this run


def fetch(url: str, timeout: int = 40) -> tuple[int, str]:
    """Fetch via curl (system trust store; python.org builds often lack one)."""
    key = hashlib.sha256(url.encode()).hexdigest()[:20]
    CACHE.mkdir(exist_ok=True)
    cached = CACHE / f"{key}.json"
    if cached.exists():
        d = json.loads(cached.read_text())
        return d["status"], d["body"]
    proc = subprocess.run(
        ["curl", "-sL", "--compressed", "-m", str(timeout), "-A", UA,
         "-w", "\n%{http_code}", url],
        capture_output=True, text=True, errors="ignore",
    )
    out = proc.stdout or ""
    body, _, code = out.rpartition("\n")
    try:
        status = int(code.strip())
    except ValueError:
        status = -1
    if status != 200:
        body = (body or proc.stderr or "")[:2000]
    cached.write_text(json.dumps({"status": status, "body": body[:400000]}))
    time.sleep(0.4)
    return status, body


def strip_tags(html_or_xml: str) -> str:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html_or_xml, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def check_cfr(title: str, section: str) -> dict:
    part = section.split(".")[0]
    url = (f"https://www.ecfr.gov/api/versioner/v1/full/{AS_OF}/title-{title}.xml"
           f"?part={part}&section={section}")
    status, body = fetch(url)
    text = strip_tags(body)
    heading = f"§ {section}"
    found = status == 200 and heading in text
    return {
        "resolver": "ecfr",
        "url": url,
        "status": status,
        "resolved": found,
        "heading_found": heading in text,
        "excerpt": text[:220] if found else text[:160],
    }


def check_usc(title: str, section: str) -> dict:
    urls = [
        f"https://www.law.cornell.edu/uscode/text/{title}/{section}",
        f"https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title{title}-section{section}&num=0&edition=prelim",
    ]
    status, text = -1, ""
    for url in urls:
        status, body = fetch(url)
        text = strip_tags(body)
        if status == 200 and len(text) > 500 and ("§" in text or "U.S.C." in text):
            return {"resolver": "usc", "url": url, "status": status, "resolved": True,
                    "heading_found": f"§{section}" in text.replace(" ", ""),
                    "excerpt": text[:220]}
    return {"resolver": "usc", "url": urls[0], "status": status, "resolved": False,
            "heading_found": False, "excerpt": text[:160]}


def classify(cite: str) -> tuple[str, tuple[str, str] | None]:
    m = CFR_RE.search(cite)
    if m:
        return "cfr", (m.group(1), m.group(2))
    m = USC_RE.search(cite)
    if m:
        return "usc", (m.group(1), m.group(2))
    if STATE_RE.search(cite):
        return "state", None
    return "other", None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)

    items = load_items()
    if args.limit:
        items = items[: args.limit]

    report: list[dict] = []
    for item in items:
        for cit in item.gold.citations:
            kind, parts = classify(cit.cite)
            row: dict[str, Any] = {"item": item.id, "cite": cit.cite, "kind": kind}
            if kind == "cfr" and parts:
                row.update(check_cfr(*parts))
            elif kind == "usc" and parts:
                row.update(check_usc(*parts))
            elif kind == "state":
                row.update({"resolver": None, "resolved": None,
                            "note": "state code: manual verification required"})
            else:
                row.update({"resolver": None, "resolved": None, "note": "unsupported type"})

            if cit.quote and row.get("resolved"):
                status, body = fetch(row["url"])
                row["quote_verbatim"] = norm(cit.quote) in norm(strip_tags(body))
            report.append(row)

    total = len(report)
    resolved = sum(1 for r in report if r.get("resolved") is True)
    failed = [r for r in report if r.get("resolved") is False]
    manual = [r for r in report if r.get("resolved") is None]
    quotes = [r for r in report if "quote_verbatim" in r]
    summary = {
        "as_of": AS_OF,
        "citations": total,
        "resolved": resolved,
        "not_resolved": len(failed),
        "manual_review": len(manual),
        "resolution_rate_of_checkable": round(resolved / max(1, resolved + len(failed)), 3),
        "quotes_checked": len(quotes),
        "quotes_verbatim": sum(1 for r in quotes if r["quote_verbatim"]),
        "failures": [{"item": r["item"], "cite": r["cite"], "status": r.get("status"),
                      "note": r.get("note")} for r in failed],
        "manual": [{"item": r["item"], "cite": r["cite"]} for r in manual],
    }

    args.out.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    (args.out / f"citations-{stamp}.json").write_text(
        json.dumps({"summary": summary, "rows": report}, indent=2))

    lines = [
        f"# Citation verification — {AS_OF}",
        "",
        f"- citations checked: {total}",
        f"- resolved: {resolved}",
        f"- not resolved: {len(failed)}",
        f"- manual (state codes): {len(manual)}",
        f"- resolution rate (checkable): {summary['resolution_rate_of_checkable']:.1%}",
        f"- quotes checked: {len(quotes)} (verbatim: {summary['quotes_verbatim']})",
        "",
        "## Failures",
        "",
    ]
    lines += [f"- {r['item']}: {r['cite']} (status {r.get('status')})" for r in failed] or ["- none"]
    lines += ["", "## Manual review required", ""]
    from collections import Counter
    counts = Counter(re.sub(r"§.*", "", r["cite"]).strip() for r in manual)
    lines += [f"- {k}: {v}" for k, v in counts.most_common()]
    (args.out / f"citations-{stamp}.md").write_text("\n".join(lines) + "\n")

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

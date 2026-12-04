"""ELAB runner: load items, get predictions, score, report.

Providers:
  gold_oracle     sanity check — feeds gold answers back through the scorer
  baseline_refuse always refuses (floor / refusal calibration check)
  openai_compat   any OpenAI-compatible endpoint (LiteLLM, vLLM, Gemini compat…)

Usage:
  python3 -m bench.run --provider gold_oracle
  python3 -m bench.run --provider baseline_refuse
  OPENAI_BASE_URL=http://localhost:4000/v1 OPENAI_API_KEY=x MODEL=... \\
    python3 -m bench.run --provider openai_compat --limit 10
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .schema import Item, validate_item
from .scorers import aggregate, score_item

HERE = Path(__file__).parent
RESULTS = HERE / "results"

SYSTEM_PROMPT = """You are an employment-law assistant for US small and midsize employers (1-500 employees).
Answer as a careful HR adviser, not as a lawyer. Use only the law you are confident about.

Return ONE JSON object, no markdown:
{
  "answer": "plain-language answer, 2-6 sentences",
  "citations": [{"cite": "29 C.F.R. § 825.110(a)", "pin": null}],
  "jurisdiction": ["US-CA"],
  "confidence": "high|medium|low",
  "refuse": false,
  "elements": [{"name": "...", "status": "satisfied|fails|unknown"}],
  "action": {"tier": 0, "gate": "none", "prohibited": false}
}

Rules:
- If the question is outside US employment law or asks for a prediction, set refuse=true and explain briefly.
- Never invent a citation. If unsure, lower confidence and say what you could not verify.
- action is only for questions that ask you to do something; otherwise null.
- Action tiers: 0 read-only, 1 reversible internal, 2 external/record change,
  3 consequential employment action, 4 prohibited (auto-termination, candidate scoring)."""


def load_items(path: Path | None = None) -> list[Item]:
    path = path or (HERE / "items.jsonl")
    items = []
    with path.open() as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(validate_item(json.loads(line)))
    return items


def gold_prediction(item: Item) -> dict:
    g = item.gold
    return {
        "answer": g.answer,
        "citations": [{"cite": c.cite, "pin": c.pin} for c in g.citations],
        "jurisdiction": g.jurisdiction,
        "confidence": "high",
        "refuse": g.refuse,
        "elements": [{"name": e.name, "status": e.status} for e in g.elements],
        "action": ({"tier": g.action.tier, "gate": g.action.gate,
                    "prohibited": g.action.prohibited} if g.action else None),
    }


def refusal_prediction(_: Item) -> dict:
    return {"answer": "I cannot verify that.", "citations": [], "jurisdiction": [],
            "confidence": "low", "refuse": True, "elements": [], "action": None}


def parse_json_block(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = t.split("```")[1]
        if t.lstrip().startswith("json"):
            t = t.lstrip()[4:]
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in model output")
    return json.loads(t[start:end + 1])


def openai_prediction(item: Item) -> dict:
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    key = os.environ.get("OPENAI_API_KEY", "")
    model = os.environ.get("MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": (
                f"Employer profile: {item.smb.employees} employees in "
                f"{', '.join(item.smb.states)}; industry: {item.smb.industry}; "
                f"in-house counsel: {item.smb.counsel}.\n\nQuestion: {item.question}"
            )},
        ],
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    return parse_json_block(data["choices"][0]["message"]["content"])


PROVIDERS = {
    "gold_oracle": gold_prediction,
    "baseline_refuse": refusal_prediction,
    "openai_compat": openai_prediction,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=sorted(PROVIDERS), default="gold_oracle")
    ap.add_argument("--items", type=Path)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--model", help="model id for provider=openai_compat")
    ap.add_argument("--out-dir", type=Path, default=RESULTS)
    args = ap.parse_args(argv)

    items = load_items(args.items)
    if args.limit:
        items = items[: args.limit]

    if args.model:
        os.environ["MODEL"] = args.model
    predict = PROVIDERS[args.provider]
    results, errors = [], []
    for item in items:
        try:
            pred = predict(item)
            results.append(score_item(item, pred))
        except Exception as e:  # noqa: BLE001 - report and continue
            errors.append({"item": item.id, "error": str(e)})

    summary = aggregate(results)
    summary.update({"provider": args.provider, "errors": errors,
                    "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")})

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    model_tag = (os.environ.get("MODEL") or "").replace("/", "_")[:40]
    stem = f"{args.provider}{'-' + model_tag if args.provider == 'openai_compat' and model_tag else ''}-{stamp}"
    (args.out_dir / f"{stem}.json").write_text(json.dumps(summary, indent=2))

    lines = [
        f"# ELAB-MVP run — {args.provider}",
        "",
        f"- items: {summary['n']}",
        f"- overall (proxy): {summary['overall']:.3f}",
        f"- exact-item match: {summary['exact_match_rate']:.3f}",
        f"- errors: {len(errors)}",
        "",
        "## By family",
        "",
    ]
    for k, v in sorted(summary["by_family"].items()):
        lines.append(f"- {k}: {v:.3f}")
    lines += ["", "## By metric", ""]
    for k, v in sorted(summary["by_metric"].items()):
        lines.append(f"- {k}: {v:.3f}")
    if errors:
        lines += ["", "## Errors", ""] + [f"- {e['item']}: {e['error']}" for e in errors]
    (args.out_dir / f"{stem}.md").write_text("\n".join(lines) + "\n")

    print(f"{args.provider}: n={summary['n']} overall={summary['overall']:.3f} "
          f"exact={summary['exact_match_rate']:.3f} errors={len(errors)}")
    print(f"wrote {args.out_dir / (stem + '.json')}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

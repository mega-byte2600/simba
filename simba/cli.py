"""Command-line surface for the Simba engine.

    python3 -m simba ask "How long must someone work to be FMLA-eligible?" \
        --state OH --employees 40
    python3 -m simba ask "..." --json
    python3 -m simba corpus

Exit codes: 0 answered, 2 refused/halted by design, 3 no verified citation,
1 bad input or missing corpus.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import plan, workflows
from .authority import AuthorityStore
from .corpus import load_authorities, load_dir
from .engine import Engine
from .llm import ExtractiveComposer
from .model import ModelError, OpenAICompatibleComposer

DEFAULT_DIR = Path("data/authorities")
DEFAULT_CORPUS = DEFAULT_DIR / "federal.jsonl"


def _load(paths: list[str]) -> list:
    if not paths:
        if not DEFAULT_DIR.exists():
            return []
        return load_dir(DEFAULT_DIR)
    out = []
    for raw in paths:
        p = Path(raw)
        out.extend(load_dir(p) if p.is_dir() else load_authorities(p))
    return out


def _footprint(states: list[str]) -> list[str]:
    out = ["US"]
    for s in states:
        s = s.strip().upper()
        if not s:
            continue
        out.append(s if s.startswith("US-") else f"US-{s}")
    return list(dict.fromkeys(out))


def _facts(pairs: list[str], employees: int | None) -> dict:
    facts: dict = {}
    if employees is not None:
        facts["employees"] = employees
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"--fact expects key=value, got {pair!r}")
        key, value = pair.split("=", 1)
        try:
            facts[key.strip()] = int(value)
        except ValueError:
            low = value.strip().lower()
            facts[key.strip()] = {"true": True, "false": False}.get(low, value.strip())
    return facts


def _print_answer(question: str, st, store: AuthorityStore) -> None:
    ans = st.answer
    assert ans is not None
    print(f"QUESTION  {question}")
    print(f"ROUTE     {st.classification}" + (f"  (halted: {st.halted})" if st.halted else ""))
    print()
    print(f"ANSWER    [{ans.confidence} confidence, authorities as of {ans.authorities_as_of}]")
    for line in _wrap(ans.answer, indent=""):
        print("  " + line)
    if ans.rule and ans.rule != ans.answer:
        print()
        print("RULE")
        for line in _wrap(ans.rule, indent=""):
            print("  " + line)
    print()
    print("EVIDENCE")
    if not ans.citations:
        print("  none verified")
    for c in ans.citations:
        auth = store.get(c.authority_id or "")
        print(f"  [{'verified' if c.verified else 'UNVERIFIED'}] {c.cite}")
        if auth and auth.source_url:
            print(f"           source: {auth.source_url}")
        if c.quote:
            for line in _wrap('"' + c.quote + '"', width=72, indent="           "):
                print(line)
    if ans.escalate:
        print()
        print("NEXT")
        for line in _wrap(ans.escalate, indent=""):
            print("  " + line)
    if ans.assumptions:
        print()
        print("ASSUMPTIONS")
        for a in ans.assumptions:
            print("  - " + a)


def _wrap(text: str, width: int = 76, indent: str = "  ") -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return [indent + line for line in lines]


def _cmd_ask(args) -> int:
    try:
        authority_list = _load(args.corpus)
    except (OSError, ValueError) as exc:
        print(f"corpus not found: {exc}", file=sys.stderr)
        return 1
    if not authority_list:
        print(f"no corpus found under {DEFAULT_DIR}\nGenerate it with: make corpus",
              file=sys.stderr)
        return 1
    try:
        facts = _facts(args.fact, args.employees)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    footprint = _footprint(args.state)
    facts.setdefault("states", [f[3:] for f in footprint if f.startswith("US-")])

    composer = ExtractiveComposer()
    if args.composer == "model":
        try:
            composer = OpenAICompatibleComposer()
        except ModelError as exc:
            print(f"model composer unavailable: {exc}", file=sys.stderr)
            return 1
    engine = Engine(AuthorityStore(authority_list), composer=composer, as_of=args.as_of)
    st = engine.run(args.question, footprint, facts)

    if args.json:
        payload = {
            "question": args.question,
            "footprint": footprint,
            "classification": st.classification,
            "halted": st.halted,
            "steps": st.steps,
            "evidence_ids": st.evidence_ids,
            "coverage": [f.to_dict() for f in st.coverage],
            "answer": st.answer.to_dict() if st.answer else None,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        _print_answer(args.question, st, engine.store)

    if st.halted == "unverified":
        return 3
    if st.halted in {"policy", "out_of_scope", "no_authority"}:
        return 2
    return 0


def _cmd_corpus(args) -> int:
    path = Path(args.path)
    if not path.exists():
        print(f"corpus not found: {path}\nGenerate it with: make corpus", file=sys.stderr)
        return 1
    auths = load_dir(path) if path.is_dir() else load_authorities(path)
    print(f"{path}: {len(auths)} authorities")
    by_j: dict[str, int] = {}
    by_t: dict[str, int] = {}
    for a in auths:
        by_j[a.jurisdiction] = by_j.get(a.jurisdiction, 0) + 1
        by_t[a.authority_type] = by_t.get(a.authority_type, 0) + 1
    print("  jurisdiction  " + ", ".join(f"{k}={v}" for k, v in sorted(by_j.items())))
    print("  type          " + ", ".join(f"{k}={v}" for k, v in sorted(by_t.items())))
    newest = max((a.retrieved_at or "" for a in auths), default="")
    if newest:
        print(f"  retrieved_at  newest {newest}")
    return 0


def _cmd_workflows(args) -> int:
    if args.workflow_id:
        item = workflows.get(args.workflow_id)
        if item is None:
            print(f"unknown workflow: {args.workflow_id}", file=sys.stderr)
            print("known: " + ", ".join(w.id for w in workflows.catalog()), file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(item.to_dict(), indent=2, ensure_ascii=False))
            return 0
        print(f"{item.rank}. {item.name}  [{item.id}]")
        print(f"   {item.annual_events_per_100} events/100 employees/yr ({item.basis}); "
              f"build={item.build}; status={item.status}; priority={item.priority}")
        print(f"   risk: {item.consequence}")
        if item.required_facts:
            print("   required facts: " + ", ".join(item.required_facts))
        print("   steps:")
        for i, step in enumerate(item.steps, 1):
            print(f"     {i}. {step}")
        if item.documents:
            print("   documents: " + ", ".join(item.documents))
        if item.authority_ids:
            print("   authorities: " + ", ".join(item.authority_ids))
        if item.gaps:
            print("   cannot yet decide (source not in corpus):")
            for need, source in item.gaps:
                print(f"     - {need}: {source}")
        return 0

    rows = workflows.catalog()
    if args.json:
        print(json.dumps([w.to_dict() for w in rows], indent=2, ensure_ascii=False))
        return 0
    print(f"{'#':>2}  {'EV/100':>6}  {'BUILD':<11} {'STATUS':<11} NAME")
    for w in rows:
        print(f"{w.rank:>2}  {w.annual_events_per_100:>6}  {w.build:<11} {w.status:<11} {w.name}")
    print()
    print("next build targets: " + ", ".join(w.id for w in workflows.build_targets()[:5]))
    return 0


def _cmd_plan(args) -> int:
    auths = _load(args.corpus)
    if not auths:
        print("corpus not found; run make corpus", file=sys.stderr)
        return 1
    store = AuthorityStore(auths)
    try:
        facts = _facts(args.fact, None)
        if args.state:
            facts["state"] = args.state
        pl = plan.build(args.workflow_id, facts, store,
                        as_of=date.fromisoformat(args.as_of) if args.as_of else None)
    except (ValueError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(pl.to_dict(), indent=2, ensure_ascii=False))
        return 0
    print(f"{pl.name}  [{pl.workflow}]  as of {pl.as_of}  status={pl.status}")
    for s in pl.steps:
        line = f"  {s.n:>2}. {s.title}"
        if s.due:
            line += f"   due {s.due}"
        if s.status != "checklist":
            line += f"   [{s.status}]"
        print(line)
        if s.citation:
            print(f"      cite: {s.citation}")
        if s.note:
            print(f"      note: {s.note}")
    if pl.documents:
        print("  documents: " + ", ".join(pl.documents))
    if pl.gaps:
        print("  cannot yet decide (source not in corpus):")
        for gap in pl.gaps:
            print(f"    - {gap['item']}: {gap['needs']}")
    return 0 if pl.status in {"ready", "checklist"} else 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="simba", description="Simba employment-law engine (CLI).")
    sub = p.add_subparsers(dest="command", required=True)

    ask = sub.add_parser("ask", help="ask one question and get a cited answer")
    ask.add_argument("question")
    ask.add_argument("--corpus", action="append", default=[], metavar="PATH",
                     help=f"corpus file or directory, repeatable (default {DEFAULT_DIR})")
    ask.add_argument("--state", action="append", default=[],
                     help="work state, repeatable (CA or US-CA)")
    ask.add_argument("--employees", type=int, default=None, help="headcount (1-500)")
    ask.add_argument("--fact", action="append", default=[], metavar="KEY=VALUE",
                     help="extra matter fact, repeatable")
    ask.add_argument("--as-of", dest="as_of", default=None, help="YYYY-MM-DD (default today)")
    ask.add_argument("--composer", choices=["extractive", "model"], default="extractive",
                     help="extractive (offline, default) or model (OpenAI-compatible endpoint)")
    ask.add_argument("--json", action="store_true", help="emit the answer contract as JSON")
    ask.set_defaults(func=_cmd_ask)

    corpus = sub.add_parser("corpus", help="summarize an authority corpus")
    corpus.add_argument("path", nargs="?", default=str(DEFAULT_DIR))
    corpus.set_defaults(func=_cmd_corpus)

    flows = sub.add_parser("workflows", help="ranked HR workflows and their build status")
    flows.add_argument("workflow_id", nargs="?", default=None,
                       help="workflow id, e.g. termination (omit for the full table)")
    flows.add_argument("--json", action="store_true", help="emit JSON")
    flows.set_defaults(func=_cmd_workflows)

    pl = sub.add_parser("plan", help="dated, cited action plan for a workflow")
    pl.add_argument("workflow_id")
    pl.add_argument("--state", default=None, help="work state (CA, NY, ...)")
    pl.add_argument("--fact", action="append", default=[], metavar="KEY=VALUE",
                    help="matter fact, repeatable (termination_date, separation_type, ...)")
    pl.add_argument("--corpus", action="append", default=[], metavar="PATH")
    pl.add_argument("--as-of", dest="as_of", default=None, help="YYYY-MM-DD")
    pl.add_argument("--json", action="store_true", help="emit JSON")
    pl.set_defaults(func=_cmd_plan)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

"""Held-out element probes.

The B-family templates were built against the bench fact patterns, so the bench
element score is fitted. These rephrasings were written separately, with the
status a lawyer would assign, to see whether the cue matcher generalizes or only
recognizes the wording it was tuned on.

    python3 -m bench.element_probe
"""
from __future__ import annotations

from simba.elements import analyze

CASES = (
    ("FLSA retaliation, 'let go'",
     "A staffer was let go a week after she complained that her overtime was unpaid.",
     {"Protected activity": "satisfied", "Adverse action": "satisfied",
      "Causal link": "satisfied"}),
    ("FMLA retaliation, returning from leave",
     "Her manager demoted her two weeks after she returned from FMLA leave.",
     {"Protected activity": "satisfied", "Adverse action": "satisfied",
      "Causal connection": "satisfied"}),
    ("ADA accommodation, paraphrased",
     "The company ignored her request for a standing desk after a back injury.",
     {"Disability": "satisfied", "Qualified individual": "unknown",
      "Accommodation request": "satisfied", "Failure to accommodate": "satisfied"}),
    ("Title VII retaliation, reporting",
     "He was passed over for promotion after reporting racist comments.",
     {"Protected activity": "satisfied", "Adverse action": "satisfied",
      "Causal link": "unknown"}),
    ("Harassment, no protected trait stated",
     "Her supervisor touched her repeatedly and nothing changed.",
     {"Unwelcome conduct": "satisfied", "Based on protected characteristic": "unknown",
      "Severe or pervasive": "satisfied", "Employer liability": "unknown"}),
)


def main() -> int:
    total = correct = 0
    detected = 0
    print(f"{'probe':<38} {'element':<34} {'expected':<10} {'got':<10} ok")
    print("-" * 100)
    for label, question, expected in CASES:
        analysis = analyze(question)
        if analysis is not None:
            detected += 1
        got = {e.name: e.status for e in analysis.elements} if analysis else {}
        for name, want in expected.items():
            total += 1
            have = got.get(name, "missing")
            ok = have == want
            correct += ok
            print(f"{label:<38} {name:<34} {want:<10} {have:<10} {'ok' if ok else 'MISS'}")
    print(f"\ntemplates detected: {detected}/{len(CASES)}")
    print(f"element statuses correct: {correct}/{total} ({correct / total:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

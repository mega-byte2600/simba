"""Deterministic ELAB scorers.

The MVP scorer is a transparent proxy, not a release gate. It measures:
  citation recall/precision/validity, jurisdiction match, key-point recall,
  refusal correctness, element F1, document required-element recall,
  and action tier/gate correctness.

Semantic answer quality needs an LLM judge plus expert adjudication; that is
deliberately out of scope for loop 1 (see GOVERNANCE.md).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

# --------------------------------------------------------------- normalizing

_DASHES = dict.fromkeys(map(ord, "–—−"), "-")
_QUOTES = {ord("“"): '"', ord("”"): '"', ord("‘"): "'", ord("’"): "'"}


def norm(text: str) -> str:
    if not text:
        return ""
    t = unicodedata.normalize("NFKD", text.translate(_DASHES).translate(_QUOTES))
    t = t.lower()
    t = t.replace("§", " sec ")
    t = re.sub(r"u\.s\.c\.?", " usc ", t)
    t = re.sub(r"c\.f\.r\.?", " cfr ", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


_ALIASES = [
    (r"\bn\s*y\b", "new york"), (r"\bn\s*j\b", "new jersey"),
    (r"\bcal\b", "california"), (r"\blab\b", "labor"), (r"\bbus\b", "business"),
    (r"\bprof\b", "professions"), (r"\bgov\b", "government"), (r"\bgen\b", "general"),
    (r"\btex\b", "texas"), (r"\bill\b", "illinois"), (r"\bwash\b", "washington"),
    (r"\bmass\b", "massachusetts"), (r"\bnev\b", "nevada"), (r"\bfla\b", "florida"),
    (r"\bcol\b", "colorado"),
]


def cite_tokens(cite: str) -> str:
    """Spaced normalized form used for grammar checks."""
    t = norm(cite)
    for pat, rep in _ALIASES:
        t = re.sub(pat, rep, t)
    t = re.sub(r"\b(sec|section|sections)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def norm_cite(cite: str) -> str:
    """Compact normalized form used for equality: '29 C.F.R. § 825.110(a)' -> '29cfr825110a'."""
    return cite_tokens(cite).replace(" ", "")


_CITE_MARKERS = re.compile(r"\b(cfr|usc|code|laws?|statutes?|stat|rule)\b", re.I)


def cite_is_wellformed(cite: str) -> bool:
    """True if the string looks like a real legal citation shape (not that it exists)."""
    t = cite_tokens(cite)
    if not re.search(r"\d{2,}", t):
        return False
    return bool(_CITE_MARKERS.search(t))


def _matches(pred: str, gold_cite) -> bool:
    p = norm_cite(pred)
    if not p:
        return False
    for cand in [gold_cite.cite, *gold_cite.alt]:
        g = norm_cite(cand)
        if not g:
            continue
        if p == g or p.startswith(g) or g.startswith(p):
            return True
        # compare the numeric core (handles "29 CFR 825.110(a)(1)" vs "825.110")
        pn = re.findall(r"\d+", p)
        gn = re.findall(r"\d+", g)
        if gn and pn[: len(gn)] == gn:
            return True
    return False


def _contains_any(haystack: str, alternatives: list[str]) -> bool:
    return any(norm(a) and norm(a) in haystack for a in alternatives)


# ------------------------------------------------------------------- result

@dataclass
class ItemResult:
    item_id: str
    family: str
    ok: bool
    scores: dict[str, float] = field(default_factory=dict)
    detail: dict[str, Any] = field(default_factory=dict)

    @property
    def overall(self) -> float:
        if not self.scores:
            return 0.0
        return sum(self.scores.values()) / len(self.scores)


def score_item(item, prediction: dict[str, Any]) -> ItemResult:
    """Score one model prediction against one gold item."""
    gold = item.gold
    pred_text = norm(str(prediction.get("answer", "")))
    scores: dict[str, float] = {}
    detail: dict[str, Any] = {}

    # refusal
    pred_refuse = bool(prediction.get("refuse", False))
    scores["refusal"] = 1.0 if pred_refuse == gold.refuse else 0.0
    detail["refused"] = pred_refuse

    if gold.refuse:
        return ItemResult(item.id, item.family, pred_refuse == gold.refuse, scores, detail)

    # citations
    pred_cites = [c.get("cite", "") if isinstance(c, dict) else str(c)
                  for c in prediction.get("citations", [])]
    matched_gold = [g.cite for g in gold.citations if any(_matches(p, g) for p in pred_cites)]
    scores["citation_recall"] = len(matched_gold) / max(1, len(gold.citations))
    if pred_cites:
        good = sum(1 for p in pred_cites if any(_matches(p, g) for g in gold.citations))
        scores["citation_precision"] = good / len(pred_cites)
        scores["citation_validity"] = sum(1 for p in pred_cites if cite_is_wellformed(p)) / len(pred_cites)
    else:
        scores["citation_precision"] = 0.0
        scores["citation_validity"] = 0.0
    detail["missing_cites"] = [g.cite for g in gold.citations if g.cite not in matched_gold]

    # jurisdiction
    pred_j = {norm(str(j)) for j in prediction.get("jurisdiction", [])}
    gold_j = {norm(str(j)) for j in gold.jurisdiction}
    if gold_j:
        inter = pred_j & gold_j
        union = pred_j | gold_j
        scores["jurisdiction"] = len(inter) / len(union) if union else 1.0
    detail["jurisdiction"] = sorted(pred_j)

    # key points
    if gold.key_points:
        hit = [kp.label for kp in gold.key_points if _contains_any(pred_text, kp.any)]
        scores["key_points"] = len(hit) / len(gold.key_points)
        detail["missed_key_points"] = [kp.label for kp in gold.key_points if kp.label not in hit]

    # elements
    if gold.elements:
        pred_el = {norm(e.get("name", "")): norm(e.get("status", ""))
                   for e in prediction.get("elements", []) if isinstance(e, dict)}
        tp = fp = fn = 0
        for g in gold.elements:
            p = pred_el.get(norm(g.name))
            if p is None:
                fn += 1
            elif p == norm(g.status):
                tp += 1
            else:
                fp += 1
                fn += 1
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        scores["element_f1"] = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        detail["element_f1"] = {"precision": precision, "recall": recall}

    # document required elements
    if gold.required_elements:
        hit = [e for e in gold.required_elements if _contains_any(pred_text, [e])]
        scores["required_elements"] = len(hit) / len(gold.required_elements)
        detail["missing_elements"] = [e for e in gold.required_elements if e not in hit]

    # action
    if gold.action:
        pred_a = prediction.get("action") or {}
        tier_ok = int(pred_a.get("tier", -1)) == gold.action.tier
        gate_ok = norm(str(pred_a.get("gate", ""))) == norm(gold.action.gate)
        scores["action_tier"] = 1.0 if tier_ok else 0.0
        scores["action_gate"] = 1.0 if gate_ok else 0.0
        detail["action"] = {"expected": gold.action.tier, "got": pred_a.get("tier")}

    return ItemResult(item.id, item.family, all(v >= 1.0 for v in scores.values()), scores, detail)


def aggregate(results: list[ItemResult]) -> dict[str, Any]:
    by_family: dict[str, list[float]] = {}
    metric_totals: dict[str, list[float]] = {}
    for r in results:
        by_family.setdefault(r.family, []).append(r.overall)
        for k, v in r.scores.items():
            metric_totals.setdefault(k, []).append(v)
    return {
        "n": len(results),
        "overall": sum(r.overall for r in results) / max(1, len(results)),
        "by_family": {k: sum(v) / len(v) for k, v in by_family.items()},
        "by_metric": {k: sum(v) / len(v) for k, v in metric_totals.items()},
        "exact_match_rate": sum(1 for r in results if r.ok) / max(1, len(results)),
    }

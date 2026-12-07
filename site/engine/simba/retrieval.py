"""Hybrid retrieval: BM25 now, dense later behind the same interface.

Deliberately not a vector database. The corpus is small, and hard filters
(jurisdiction, status, date) must apply before ranking.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from .authority import Authority

STOP = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "is",
    "are", "was", "were", "be", "been", "do", "does", "did", "we", "our", "you",
    "your", "it", "this", "that", "at", "by", "as", "if", "can", "must", "should",
}

TOKEN = re.compile(r"[a-z0-9]+(?:[\-.][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


@dataclass(frozen=True)
class Scored:
    authority: Authority
    score: float


class Reranker(Protocol):
    def rerank(self, query: str, docs: list[Scored]) -> list[Scored]: ...


class BM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1, self.b = k1, b

    def rank(self, query: str, docs: list[Authority], top_k: int = 5) -> list[Scored]:
        if not docs:
            return []
        q = tokenize(query)
        if not q:
            return []
        doc_tokens = [tokenize(d.text + " " + d.citation) for d in docs]
        n = len(docs)
        avgdl = sum(len(t) for t in doc_tokens) / max(1, n)
        df = Counter()
        for toks in doc_tokens:
            for term in set(toks):
                df[term] += 1
        scored: list[Scored] = []
        for doc, toks in zip(docs, doc_tokens):
            tf = Counter(toks)
            dl = len(toks) or 1
            s = 0.0
            for term in q:
                if term not in tf:
                    continue
                idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
                denom = tf[term] + self.k1 * (1 - self.b + self.b * dl / avgdl)
                s += idf * tf[term] * (self.k1 + 1) / denom
            if s > 0:
                scored.append(Scored(doc, s))
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:top_k]


# HR terms with the same root but different surface forms. BM25 is exact-token,
# so a question saying "harassed" misses a document saying "harassment".
STEM_GROUPS = (
    ("harass", "harassed", "harassment", "harassing", "harasser"),
    ("discriminat", "discriminate", "discriminated", "discrimination", "discriminatory"),
    ("terminat", "terminate", "terminated", "termination", "terminating"),
    ("retaliat", "retaliate", "retaliated", "retaliation", "retaliatory"),
    ("accommodat", "accommodate", "accommodated", "accommodation", "accommodations"),
    ("compensat", "compensate", "compensated", "compensation"),
    ("eligib", "eligible", "eligibility", "ineligible"),
)
_EXPANSION: dict[str, tuple[str, ...]] = {
    word: group for group in STEM_GROUPS for word in group
}


def expand_query(query: str) -> str:
    tokens = tokenize(query)
    extra: list[str] = []
    for token in tokens:
        group = _EXPANSION.get(token)
        if group:
            extra.extend(w for w in group if w not in tokens)
    return query + (" " + " ".join(dict.fromkeys(extra)) if extra else "")


class HybridRetriever:
    """BM25 + optional reranker. Dense retrieval slots in as a second ranker."""

    def __init__(self, bm25: BM25 | None = None, reranker: Reranker | None = None) -> None:
        self.bm25 = bm25 or BM25()
        self.reranker = reranker

    def retrieve(self, query: str, docs: list[Authority], top_k: int = 5) -> list[Scored]:
        ranked = self.bm25.rank(expand_query(query), docs, top_k=max(top_k * 3, top_k))
        if self.reranker:
            ranked = self.reranker.rerank(query, ranked)
        return ranked[:top_k]

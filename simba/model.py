"""Model-backed composer behind the same Composer protocol.

The model may only *select and quote* from the evidence it is given. It cannot
create authority: every citation it returns is resolved and every quote is
checked verbatim by `simba.verify` before it reaches the answer. A hallucinated
quote is dropped, and an answer with no verified citation is refused.

Configuration (all environment, no credential store access):

    SIMBA_MODEL_BASE_URL   e.g. https://api.openai.com/v1 or http://localhost:4000/v1
    SIMBA_MODEL_API_KEY    bearer token
    SIMBA_MODEL            model name, e.g. gpt-4o-mini

No key is required to import or test this module; `parse_draft` is pure and the
transport is covered by a local stub server test.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

from .authority import Authority
from .llm import Draft

SYSTEM_PROMPT = """You are a US employment-law research assistant for employers with 1-500 employees.
Answer only from the EVIDENCE provided. Quote verbatim; never paraphrase inside a quote.
If the evidence does not answer the question, return no citations and confidence "low".
Return JSON only, with this shape:
{"answer": "...", "rule": "...", "citations": [{"citation": "...", "quote": "..."}],
 "confidence": "high" | "medium" | "low"}
The "citation" must be one of the evidence citations, exactly as written."""

MAX_QUOTE = 900


class ModelError(RuntimeError):
    pass


class OpenAICompatibleComposer:
    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 model: str | None = None, timeout: int = 60) -> None:
        self.base_url = (base_url or os.environ.get("SIMBA_MODEL_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("SIMBA_MODEL_API_KEY", "")
        self.model = model or os.environ.get("SIMBA_MODEL", "")
        self.timeout = timeout
        if not self.base_url or not self.model:
            raise ModelError("set SIMBA_MODEL_BASE_URL and SIMBA_MODEL to use the model composer")

    def _payload(self, question: str, evidence: list[Authority], facts: dict) -> dict:
        blocks = []
        for a in evidence:
            blocks.append(f"[{a.citation}] ({a.jurisdiction})\n{a.text}")
        user = (f"QUESTION: {question}\nFACTS: {json.dumps(facts, sort_keys=True)}\n\n"
                "EVIDENCE:\n\n" + "\n\n".join(blocks))
        return {
            "model": self.model,
            "temperature": 0,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                         {"role": "user", "content": user}],
        }

    def _post(self, payload: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json",
                     "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")[:300]
            raise ModelError(f"model endpoint HTTP {exc.code}: {body}") from exc
        except Exception as exc:
            raise ModelError(f"model call failed: {exc}") from exc

    def compose(self, question: str, evidence: list[Authority], facts: dict) -> Draft:
        if not evidence:
            return Draft("I could not find authority for this question.", "", [], "low")
        data = self._post(self._payload(question, evidence, facts))
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelError(f"unexpected model response: {str(data)[:200]}") from exc
        return parse_draft(content, evidence)


def _extract_json(text: str) -> dict:
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ModelError("model did not return JSON")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise ModelError(f"invalid JSON from model: {exc}") from exc


def parse_draft(text: str, evidence: list[Authority]) -> Draft:
    """Validate shape only. Truth is the verifier's job, not this parser's."""
    obj = _extract_json(text)
    answer = str(obj.get("answer", "")).strip()
    rule = str(obj.get("rule", "")).strip()
    confidence = str(obj.get("confidence", "low")).lower()
    if confidence not in {"high", "medium", "low"}:
        confidence = "low"

    allowed = {a.citation for a in evidence}
    cited: list[tuple[str, str | None]] = []
    for item in obj.get("citations") or []:
        if not isinstance(item, dict):
            continue
        cite = str(item.get("citation", "")).strip()
        quote = item.get("quote")
        quote = str(quote).strip()[:MAX_QUOTE] if isinstance(quote, str) else None
        if cite not in allowed:
            continue                      # a citation we did not supply is discarded here
        cited.append((cite, quote))

    if not answer and not cited:
        return Draft("I could not verify an answer from the sources provided.", "", [], "low")
    return Draft(answer, rule, cited, confidence)  # type: ignore[arg-type]

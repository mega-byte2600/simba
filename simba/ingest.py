"""Primary-source ingestion into Authority records.

Only eCFR for now: federal regulations are the part of the corpus that has a
stable, machine-readable, dated source. State codes need their own resolvers
(CA leginfo and NJ are Cloudflare-walled; NY has an API).

The parser is deliberately dumb: it extracts the section heading and paragraph
text verbatim and never summarizes. A quote that does not appear in the source
must fail verification, so ingestion must not paraphrase.
"""
from __future__ import annotations

import gzip
import html
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta

from .authority import Authority

ECFR_FULL = "https://www.ecfr.gov/api/versioner/v1/full/{as_of}/title-{title}.xml"
USER_AGENT = "simba-corpus/0.1 (authority ingestion; contact: project owner)"


class IngestError(RuntimeError):
    pass


def ecfr_citation(title: int, section: str) -> str:
    return f"{title} C.F.R. § {section}"


def authority_id(title: int, section: str) -> str:
    return f"ecfr-{title}-{section.replace('.', '-')}"


def ecfr_url(title: int, section: str, as_of: str) -> str:
    part = section.split(".", 1)[0]
    query = urllib.parse.urlencode({"part": part, "section": section})
    return f"{ECFR_FULL.format(as_of=as_of, title=title)}?{query}"


def _clean(text: str) -> str:
    text = html.unescape(text or "")
    return re.sub(r"\s+", " ", text).strip()


def parse_ecfr_section(xml: bytes | str, title: int, section: str,
                       as_of: str, retrieved_at: str | None = None) -> Authority:
    """Parse one eCFR section document into an Authority. Raises IngestError."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise IngestError(f"title {title} § {section}: not XML: {exc}") from exc

    head = root.find("HEAD")
    heading = _clean("".join(head.itertext())) if head is not None else ""
    paragraphs = [_clean("".join(p.itertext())) for p in root.iter("P")]
    body = " ".join(p for p in paragraphs if p)
    if not body:
        raise IngestError(f"title {title} § {section}: no paragraph text in response")

    return Authority(
        id=authority_id(title, section),
        citation=ecfr_citation(title, section),
        text=(heading + " " + body).strip(),
        jurisdiction="US",
        authority_type="regulation",
        status="in_force",
        effective_from=None,
        effective_to=None,
        source_url=ecfr_url(title, section, as_of),
        retrieved_at=retrieved_at or date.today().isoformat(),
    )


def fetch_ecfr_section(title: int, section: str, as_of: str | None = None,
                       timeout: int = 45, max_lookback: int = 14) -> tuple[bytes, str]:
    """Fetch the section document and the date actually served.

    eCFR returns 406 unless compression is allowed, and 404 for a date it has no
    snapshot for (including today, before the daily build lands). Step back up
    to max_lookback days and return the date that worked, so the caller records
    the snapshot date rather than claiming a version that does not exist.
    """
    start = date.fromisoformat(as_of or date.today().isoformat())
    last_error = ""
    for offset in range(max_lookback + 1):
        served = (start - timedelta(days=offset)).isoformat()
        req = urllib.request.Request(
            ecfr_url(title, section, served),
            headers={"Accept-Encoding": "gzip", "User-Agent": USER_AGENT,
                     "Accept": "application/xml"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip" or payload[:2] == b"\x1f\x8b":
                    payload = gzip.decompress(payload)
                return payload, served
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                last_error = f"no snapshot for {served}"
                continue
            raise IngestError(f"title {title} § {section}: HTTP {exc.code} for {served}") from exc
        except Exception as exc:  # urllib raises a zoo of exception types
            raise IngestError(f"title {title} § {section}: fetch failed: {exc}") from exc
    raise IngestError(f"title {title} § {section}: no snapshot in the last "
                      f"{max_lookback} days ({last_error})")


def build_authority(title: int, section: str, as_of: str | None = None,
                    timeout: int = 45) -> Authority:
    payload, served = fetch_ecfr_section(title, section, as_of, timeout)
    return parse_ecfr_section(payload, title, section, served)

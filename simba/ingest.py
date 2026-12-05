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
USC_LINK = "https://www.govinfo.gov/link/uscode/{title}/{section}"
USER_AGENT = "simba-corpus/0.1 (authority ingestion; contact: project owner)"

# GPO wraps every section in the same navigation boilerplate; none of it is law.
USC_BOILERPLATE = ("U.S.C. Title", "United States Code,", "CHAPTER ", "SUBCHAPTER ",
                   "Sec. ", "From the U.S. Government Publishing Office", "www.gpo.gov")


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


# --------------------------------------------------------------------------
# U.S. Code via GPO (govinfo). The link service resolves an edition PDF; the
# sibling HTML is the same section and keeps paragraph structure.
# --------------------------------------------------------------------------

def usc_citation(title: int, section: str) -> str:
    return f"{title} U.S.C. § {section}"


def usc_authority_id(title: int, section: str) -> str:
    return f"usc-{title}-{section}"


def _usc_html_url(title: int, section: str, timeout: int = 45) -> str:
    req = urllib.request.Request(
        USC_LINK.format(title=title, section=section),
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final = resp.geturl()
    except Exception as exc:
        raise IngestError(f"title {title} U.S.C. § {section}: link failed: {exc}") from exc
    if "/pdf/" not in final:
        raise IngestError(f"title {title} U.S.C. § {section}: unexpected target {final}")
    return final.replace("/pdf/", "/html/").replace(".pdf", ".htm")


def _paragraphs(html_text: str, statutory_only: bool = False) -> list[str]:
    out = []
    for match in re.finditer(r"<p([^>]*)>(.*?)</p>", html_text, re.S | re.I):
        if statutory_only:
            attrs = match.group(1)
            cls = re.search(r'class="([^"]*)"', attrs)
            if not cls or "statutory-body" not in cls.group(1):
                continue
        text = _clean(re.sub(r"<[^>]+>", "", match.group(2)))
        if text:
            out.append(text)
    return out


def parse_usc_section(html_text: bytes | str, title: int, section: str,
                      source_url: str | None = None,
                      retrieved_at: str | None = None) -> Authority:
    if isinstance(html_text, bytes):
        html_text = html_text.decode("utf-8", errors="ignore")
    # GPO marks the operative text with statutory-body classes and puts amendment
    # notes, editorial notes and source credits in note-body. Only the former is law.
    paragraphs = _paragraphs(html_text, statutory_only=True)
    if not paragraphs:
        paragraphs = [p for p in _paragraphs(html_text)
                      if not any(p.startswith(prefix) for prefix in USC_BOILERPLATE)]
    body = " ".join(paragraphs)
    if not body or len(body) < 40:
        raise IngestError(f"title {title} U.S.C. § {section}: no statutory text found")
    return Authority(
        id=usc_authority_id(title, section),
        citation=usc_citation(title, section),
        text=body,
        jurisdiction="US",
        authority_type="statute",
        status="in_force",
        source_url=source_url or f"https://www.govinfo.gov/link/uscode/{title}/{section}",
        retrieved_at=retrieved_at or date.today().isoformat(),
    )


def fetch_usc_section(title: int, section: str, timeout: int = 45) -> tuple[bytes, str]:
    url = _usc_html_url(title, section, timeout)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip" or payload[:2] == b"\x1f\x8b":
                payload = gzip.decompress(payload)
            return payload, url
    except Exception as exc:
        raise IngestError(f"title {title} U.S.C. § {section}: fetch failed: {exc}") from exc


def build_usc_authority(title: int, section: str, timeout: int = 45) -> Authority:
    payload, url = fetch_usc_section(title, section, timeout)
    return parse_usc_section(payload, title, section, url)

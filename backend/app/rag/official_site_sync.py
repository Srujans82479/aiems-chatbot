"""Safe, allowlisted live sync from the official AIEMS website (https://aiems.edu.in/).

Fetches key official pages periodically (or on demand from the Admin Panel), strips
HTML scripts/nav/footer boilerplate using Python's stdlib `html.parser`, and writes
`backend/knowledge_base/official_site_live_sync.txt` only when visible text actually
changes. If the site is unreachable or offline, the previous snapshot is kept intact
so AURA never loses verified data.
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

ALLOWED_HOSTS = {"aiems.edu.in", "www.aiems.edu.in"}
DEFAULT_OFFICIAL_URLS: tuple[tuple[str, str], ...] = (
    ("Homepage", "https://aiems.edu.in/"),
    ("Admissions", "https://aiems.edu.in/admissions/"),
    ("About AIEMS", "https://aiems.edu.in/about-aiems/"),
    ("Contact", "https://aiems.edu.in/contact/"),
    ("Hostel", "https://aiems.edu.in/hostel/"),
    ("Library", "https://aiems.edu.in/library/"),
    ("Placements", "https://aiems.edu.in/training-placements/"),
)

_SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "header", "nav", "footer", "form"}
_BLOCK_TAGS = {
    "p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6",
    "tr", "td", "th", "section", "article",
}


class _VisibleTextParser(HTMLParser):
    """Extracts clean visible body lines while skipping scripts, styles, nav, and footer."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _SKIP_TAGS:
            self._skip_depth += 1
        elif t in _BLOCK_TAGS and self._skip_depth == 0:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t in _BLOCK_TAGS and self._skip_depth == 0:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            cleaned = data.strip()
            if cleaned:
                self._parts.append(cleaned + " ")

    def get_lines(self) -> list[str]:
        raw = "".join(self._parts)
        lines: list[str] = []
        seen: set[str] = set()
        for ln in raw.splitlines():
            line = re.sub(r"\s+", " ", ln).strip()
            # Filter tiny fragments and repeated UI chrome
            if len(line) < 20 or line.lower() in seen:
                continue
            seen.add(line.lower())
            lines.append(line)
        return lines


def _is_allowed_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and (parsed.hostname or "").lower() in ALLOWED_HOSTS


def extract_clean_text_from_html(html: str, max_chars: int = 3500) -> str:
    """Converts raw HTML from an official AIEMS page into clean, deduplicated text."""
    parser = _VisibleTextParser()
    parser.feed(html)
    lines = parser.get_lines()
    out: list[str] = []
    total = 0
    for line in lines:
        if total + len(line) + 1 > max_chars:
            break
        out.append(line)
        total += len(line) + 1
    return "\n".join(out).strip()


def _fetch_official_page(client: httpx.Client, url: str) -> str:
    """Fetches an allowlisted HTTPS AIEMS page, verifying redirects stay on aiems.edu.in."""
    current_url = url
    for _ in range(3):
        if not _is_allowed_url(current_url):
            raise ValueError(f"Blocked non-official URL: {current_url}")
        resp = client.get(current_url, follow_redirects=False)
        if resp.status_code in {301, 302, 303, 307, 308}:
            location = resp.headers.get("location")
            if not location:
                raise ValueError("Redirect missing location header.")
            current_url = urljoin(current_url, location)
            continue
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "html" not in content_type.lower() and "text" not in content_type.lower():
            raise ValueError(f"Unexpected content type: {content_type}")
        return resp.text
    raise ValueError("Too many redirects.")


@dataclass
class OfficialSyncResult:
    changed: bool
    pages_checked: int
    pages_fetched: int
    synced_at: str
    errors: list[str] = field(default_factory=list)


def sync_official_website_to_kb(
    kb_dir: Path,
    urls: list[str] | None = None,
    timeout_seconds: float = 10.0,
) -> OfficialSyncResult:
    """Fetches official aiems.edu.in pages and updates official_site_live_sync.txt if changed."""
    page_specs: list[tuple[str, str]]
    if urls:
        page_specs = [
            (urlparse(u).path.strip("/") or "Homepage", u)
            for u in urls
            if _is_allowed_url(u)
        ]
    else:
        page_specs = list(DEFAULT_OFFICIAL_URLS)

    fetched_sections: list[str] = []
    errors: list[str] = []
    pages_fetched = 0

    headers = {
        "User-Agent": "AURA-AIEMS-KnowledgeSync/1.0 (+https://aiems.edu.in/)",
        "Accept": "text/html,application/xhtml+xml",
    }

    with httpx.Client(timeout=timeout_seconds, headers=headers) as client:
        for label, url in page_specs:
            try:
                html = _fetch_official_page(client, url)
                text = extract_clean_text_from_html(html)
                if text:
                    fetched_sections.append(f"[{label}] ({url})\n{text}\n")
                    pages_fetched += 1
            except Exception as exc:
                errors.append(f"{url}: {exc}")

    now_iso = datetime.now(timezone.utc).isoformat()
    if pages_fetched == 0:
        return OfficialSyncResult(
            changed=False,
            pages_checked=len(page_specs),
            pages_fetched=0,
            synced_at=now_iso,
            errors=errors,
        )

    header = (
        "TITLE: Official AIEMS Website Live Snapshot\n"
        "CATEGORY: Official Website Sync\n"
        "SOURCE_URL: https://aiems.edu.in/\n\n"
        f"Live content extracted from https://aiems.edu.in/ (synced {now_iso[:10]}).\n\n"
    )
    rendered = header + "\n".join(fetched_sections).strip() + "\n"
    # Compare body without the date stamp so daily unchanged pages don't trigger needless reindexes
    new_body = "\n".join(fetched_sections).strip()

    kb_dir.mkdir(parents=True, exist_ok=True)
    target = kb_dir / "official_site_live_sync.txt"
    if target.exists():
        existing = target.read_text(encoding="utf-8", errors="replace")
        existing_body = existing.split(").\n\n", 1)[1].strip() if ").\n\n" in existing else existing.strip()
        if existing_body == new_body:
            return OfficialSyncResult(
                changed=False,
                pages_checked=len(page_specs),
                pages_fetched=pages_fetched,
                synced_at=now_iso,
                errors=errors,
            )

    target.write_text(rendered, encoding="utf-8")
    return OfficialSyncResult(
        changed=True,
        pages_checked=len(page_specs),
        pages_fetched=pages_fetched,
        synced_at=now_iso,
        errors=errors,
    )

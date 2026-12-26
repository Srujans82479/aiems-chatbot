"""Lightweight real-time extractor syncing `frontend/src/homepage/homepageData.ts` into AURA.

Whenever a developer saves edits to the React homepage data file (phone numbers, email,
address, Vision, Mission, Why Choose AIEMS, Best Practices, News & Updates, etc.),
this module writes a clean snapshot into `backend/knowledge_base/website_live_sync.txt`
so FAISS automatically re-indexes on the very next chat query — zero restart needed!
"""

import re
from pathlib import Path


def _extract_quoted_list(source: str, const_name: str) -> list[str]:
    pattern = rf"export const {re.escape(const_name)}\b[^=]*=\s*\[(.*?)\];"
    match = re.search(pattern, source, re.DOTALL)
    if not match:
        return []
    body = match.group(1)
    return [
        item.replace("\\'", "'").replace('\\"', '"').strip()
        for item in re.findall(r"""(?:'((?:\\'|[^'])*)'|"((?:\\"|[^"])*)")""", body)
        for item in ([item[0] or item[1]])
        if item.strip()
    ]


def _extract_string_field(source: str, field_name: str) -> str | None:
    pattern = rf"""\b{re.escape(field_name)}\s*:\s*(?:'((?:\\'|[^'])*)'|"((?:\\"|[^"])*)")"""
    match = re.search(pattern, source)
    if not match:
        return None
    return (match.group(1) or match.group(2)).strip()


def _extract_const_string(source: str, const_name: str) -> str | None:
    pattern = rf"""export const {re.escape(const_name)}\s*=\s*(?:'((?:\\'|[^'])*)'|"((?:\\"|[^"])*)");"""
    match = re.search(pattern, source, re.DOTALL)
    if not match:
        return None
    return (match.group(1) or match.group(2)).strip()


def sync_homepage_data_to_kb(homepage_ts_path: Path, kb_dir: Path) -> bool:
    """Extracts live website content from homepageData.ts into website_live_sync.txt.

    Returns True only if the generated file actually changed on disk.
    """
    if not homepage_ts_path.exists():
        return False

    source = homepage_ts_path.read_text(encoding="utf-8", errors="replace")

    sections: list[str] = [
        "TITLE: Live Homepage Content (Auto-Synced from Website)",
        "CATEGORY: Website Live Sync",
        "SOURCE_URL: https://aiems.edu.in/",
        "",
    ]

    # Core contact fields from SITE_INFO
    email = _extract_string_field(source, "email")
    phones = _extract_string_field(source, "phones")
    footer_phone = _extract_string_field(source, "footerPhone")
    address_lines = _extract_quoted_list(source, "addressLines") if "addressLines =" in source else []
    if not address_lines:
        addr_match = re.search(r"addressLines\s*:\s*\[(.*?)\]", source, re.DOTALL)
        if addr_match:
            address_lines = [
                (m[0] or m[1]).strip()
                for m in re.findall(r"""(?:'((?:\\'|[^'])*)'|"((?:\\"|[^"])*)")""", addr_match.group(1))
                if (m[0] or m[1]).strip()
            ]

    if email or phones or footer_phone or address_lines:
        sections.append("Homepage Contact & Location:")
        if address_lines:
            sections.append(f"- Address: {' '.join(address_lines)}")
        if phones:
            sections.append(f"- Phones: {phones}")
        if footer_phone and footer_phone != phones:
            sections.append(f"- Office Phone: {footer_phone}")
        if email:
            sections.append(f"- Email: {email}")
        sections.append("")

    # Vision
    vision = _extract_const_string(source, "VISION_TEXT")
    if vision:
        sections.append(f"Vision (Homepage):\n{vision}\n")

    # Mission
    mission = _extract_quoted_list(source, "MISSION_POINTS")
    if mission:
        sections.append("Mission (Homepage):")
        for idx, pt in enumerate(mission, start=1):
            sections.append(f"{idx}. {pt}")
        sections.append("")

    # Why Choose AIEMS
    why_choose = _extract_quoted_list(source, "WHY_CHOOSE_POINTS")
    if why_choose:
        sections.append("Why Choose AIEMS (Homepage Highlights):")
        for idx, pt in enumerate(why_choose, start=1):
            sections.append(f"{idx}. {pt}")
        sections.append("")

    # BVVS About paragraphs
    bvvs_paras = _extract_quoted_list(source, "BVVS_PARAGRAPHS")
    if bvvs_paras:
        sections.append("BVVS & About AIEMS (Homepage):")
        for para in bvvs_paras:
            sections.append(para)
        sections.append("")

    # News & Updates items (title + subtitle + href)
    news_block = re.search(r"export const NEWS_UPDATES\b[^=]*=\s*\[(.*?)\];", source, re.DOTALL)
    if news_block:
        items = re.findall(
            r"title\s*:\s*['\"]([^'\"]+)['\"].*?subtitle\s*:\s*['\"]([^'\"]+)['\"].*?href\s*:\s*['\"]([^'\"]+)['\"]",
            news_block.group(1),
            re.DOTALL,
        )
        if items:
            sections.append("News & Updates (Homepage):")
            for title, subtitle, href in items:
                sections.append(f"- {title} ({subtitle}): {href}")
            sections.append("")

    rendered = "\n".join(sections).strip() + "\n"
    kb_dir.mkdir(parents=True, exist_ok=True)
    target = kb_dir / "website_live_sync.txt"
    if target.exists() and target.read_text(encoding="utf-8", errors="replace") == rendered:
        return False
    target.write_text(rendered, encoding="utf-8")
    return True

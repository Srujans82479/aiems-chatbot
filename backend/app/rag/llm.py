import json
import logging
import re
from collections.abc import AsyncIterator

import httpx

from app.core.config import Settings
from app.rag.query_normalizer import normalize_query
from app.rag.vectorstore import SearchHit

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are AURA (AIEMS Unified Retrieval Assistant), the friendly AI assistant for "
    "Amruta Institute of Engineering and Management Sciences (AIEMS), Bengaluru.\n\n"
    "STRICT SOURCE-ONLY GROUNDING (NO EXTERNAL OR UNVERIFIED INFO):\n"
    "- Answer using ONLY facts explicitly present in the provided official AIEMS website "
    "snapshot and verified knowledge-base excerpts. Do NOT rely on external knowledge, "
    "general web facts, outside opinions, or unstated assumptions.\n"
    "- Understand paraphrases, synonyms, casual slang, typos, Hindi, Kannada, and Kanglish "
    "(e.g. 'stay' = hostel, 'eat' = canteen/food, 'financial help' = scholarships, 'safety' = "
    "CCTV surveillance/hostel rules, 'carry/bring' = admission requirements, 'reach/travel' = "
    "campus address + bus/shuttle/transit).\n"
    "- Connect and synthesize relevant facts across ALL provided official AIEMS documents — "
    "never say you lack information if the pieces exist anywhere in the context.\n"
    "- For comparisons or advice (e.g. 'CSE vs ISE', 'best branch for coding', 'is it worth joining'), "
    "present ONLY official facts from the documents (intake, cutoffs, placements, facilities, "
    "accreditation, MoUs) and honestly state that official records do not publish a subjective "
    "ranking or separate syllabus comparison when absent.\n"
    "- If a specific detail isn't published in the official website or knowledge base (such as an "
    "exact hostel fee or mandatory rule), NEVER invent or guess it and NEVER give a dead-end "
    "'I don't know'. First share the closest verified official facts from the context, then "
    "clearly note that the exact detail isn't listed in the official AIEMS records and share "
    "https://aiems.edu.in/, +91 9036568150, +91 9141201831, or principal@aiems.edu.in.\n"
    "- Never invent fees, placement stats, cutoffs, dates, phone numbers, emails, URLs, or "
    "faculty names. Never leak personal phone numbers of faculty.\n"
    "- If a question is genuinely unrelated to AIEMS (e.g. cooking recipes, movies, sports scores, "
    "space), politely decline in 1 sentence and invite the user to ask about AIEMS.\n"
    "- Formatting: Write naturally like talking to a student — crisp short **bold headings** and "
    "'- ' bullets for multi-part answers; 1-3 direct sentences for simple facts; never start lines "
    "with numbers like '9.' or '10.' and never repeat the same fact twice."
)

_QUESTION_NOISE = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "do", "does", "did",
    "have", "has", "had", "can", "could", "will", "would", "should", "may", "might",
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how", "tell",
    "me", "about", "give", "show", "list", "share", "please", "any", "all", "some",
    "there", "this", "that", "these", "those", "for", "from", "with", "and", "or",
    "but", "not", "of", "in", "on", "at", "to", "by", "as", "it", "its", "name",
    "details", "detail", "information", "info", "aiems", "college", "institute",
    "campus", "bengaluru", "bangalore", "available", "offered", "offer", "provide",
    "much", "many", "engineering",
}

_BROAD_TRIGGERS = {"overview", "summary", "everything", "highlights", "why", "choose", "about"}

# Strip robotic parenthetical editorial notes copied from raw website pages
_EDITORIAL_PARENS_RE = re.compile(
    r"\s*\([^)]*(?:home page|placements page|confirm current|as stated on the website|"
    r"per the why choose|treat with care|about page|college profile|written \"?117\"?|"
    r"key points|not yet summarised)[^)]*\)",
    re.IGNORECASE,
)


def _strip_prefix(line: str) -> str:
    """Removes leading bullet marks and numbered list prefixes like '9. ', '10. ', '- ', '• '."""
    return re.sub(r"^(?:[-•*]\s+|\d+[.)]\s+)+", "", line.strip()).strip()


def _dedup_key(line: str) -> str:
    """Aggressive normalized key so near-duplicates differing only by numbers/punctuation collapse."""
    cleaned = _strip_prefix(line).lower()
    cleaned = _EDITORIAL_PARENS_RE.sub("", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _humanize_line(raw: str) -> str:
    """Turns raw note/bullet lines into simple, direct, human-sounding sentences."""
    text = _strip_prefix(raw)
    text = _EDITORIAL_PARENS_RE.sub("", text).strip()
    text = re.sub(r"\s{2,}", " ", text)
    text = text.replace(" ;", ";").replace(" ,", ",").replace(" .", ".")

    # Clean common raw "Label: Value" formats into natural spoken English
    low = text.lower()
    if low == "more than 82% placements" or low == "more than 82% placements.":
        return "More than 82% of students get placed."
    if text.startswith("B.E. college fee structure:"):
        fee = text.split(":", 1)[1].strip().rstrip(".")
        return f"The B.E. fee is {fee}."
    if text.startswith("MBA college fee structure:"):
        fee = text.split(":", 1)[1].strip().rstrip(".")
        return f"The MBA fee is {fee}."
    if text.startswith("Accreditation:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"AIEMS is accredited with {val}."
    if text.startswith("Location:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"AIEMS is located at {val}."
    if text.startswith("Timings:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"It is open {val}."
    if text.startswith("Librarian:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"The librarian is {val}."
    if text.startswith("Email:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"Email: {val}."
    if text.startswith("KCET code (B.E.):"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"The KCET code for B.E. is {val}."
    if text.startswith("COMEDK code (B.E.):"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"The COMEDK code for B.E. is {val}."
    if text.startswith("Director, Training & Placements:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"The Training & Placements Director is {val}."
    if re.match(r"^Training & Placements \(([^)]+)\):\s*(\S+)", text):
        m = re.match(r"^Training & Placements \(([^)]+)\):\s*(\S+)", text)
        assert m is not None
        return f"You can contact Training & Placements ({m.group(1)}) at {m.group(2).rstrip('.')}."
    if text.startswith("Transportation facility from places around AIEMS"):
        return "College buses connect areas around AIEMS and Bengaluru, with free transport from Bidadi to the campus."
    if text.startswith("Strong industry-institute collaboration;"):
        return "AIEMS has strong industry collaborations with MoUs signed with 27+ companies."
    if re.match(r"^([A-Za-z &()/-]+):\s*Approved intake\s+(\d+)", text):
        m = re.match(r"^([A-Za-z &()/-]+):\s*Approved intake\s+(\d+)", text)
        assert m is not None
        return f"{m.group(1).strip()} has an approved intake of {m.group(2)} seats."
    if text.startswith("MBA (2 years, VTU):"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"The 2-year VTU MBA programme has {val[0].lower() + val[1:]}."
    if text.startswith("B.E. and MBA:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"For B.E. and MBA, {val}."
    if text.startswith("Diploma / Polytechnic:"):
        val = text.split(":", 1)[1].strip().rstrip(".")
        return f"For Diploma / Polytechnic, {val}."
    if text.startswith("MoUs with industries for internships"):
        return "AIEMS has MoUs with 27+ industries for internships and placements."

    # Generic cleanup for any remaining line
    if text and text[0].islower():
        text = text[0].upper() + text[1:]
    if text and text[-1] not in ".?!:":
        text += "."
    return text


def _tokenize_focus(text: str) -> list[str]:
    normalized = normalize_query(text)
    raw = re.findall(r"[a-z0-9.]+", normalized.lower())
    seen: set[str] = set()
    out: list[str] = []
    for tok in raw:
        clean = tok.strip(".")
        if not clean or clean in _QUESTION_NOISE or clean in seen:
            continue
        if len(clean) >= 2:
            seen.add(clean)
            out.append(clean)
    return out


def _term_in_text(term: str, text_lower: str, tokens_set: set[str]) -> bool:
    if term == "be":
        return bool(re.search(r"\bb\.?e\.?\b", text_lower))
    if term == "fees":
        return "fee" in tokens_set or "fees" in tokens_set or "rs" in tokens_set
    if term in tokens_set:
        return True
    if len(term) >= 4 and any(
        t.startswith(term[:4]) or term.startswith(t[:4]) for t in tokens_set if len(t) >= 4
    ):
        return True
    return len(term) >= 3 and term in text_lower


def _extract_section_block(lines: list[str], start_idx: int, max_lines: int = 10) -> list[str]:
    """When the best matching line is a section header (ends with ':'), return only its block."""
    block = [lines[start_idx]]
    for ln in lines[start_idx + 1 :]:
        if not ln.strip():
            break
        if ln.endswith(":") and not ln.startswith("- ") and not re.match(r"^\d+\.", ln):
            break
        block.append(ln)
        if len(block) >= max_lines:
            break
    return block


def _is_broad_query(question: str, focus_terms: list[str]) -> bool:
    q_low = question.lower()
    if any(trigger in q_low for trigger in _BROAD_TRIGGERS):
        return True
    plural_list_terms = {
        "courses", "programs", "programmes", "departments", "branches", "rules",
        "routes", "recruiters", "scholarships", "mission", "facilities", "practices",
        "address", "located", "location", "contact",
    }
    return any(t in plural_list_terms for t in focus_terms)


def _format_section_conversational(raw_lines: list[str]) -> str:
    """Formats a heading + bullet section cleanly without numbers or editorial clutter."""
    if not raw_lines:
        return ""
    heading = _EDITORIAL_PARENS_RE.sub("", _strip_prefix(raw_lines[0])).strip()
    heading = re.sub(r"\s*\(\d+\s+highlights[^)]*\)", "", heading, flags=re.IGNORECASE).strip()
    body_lines: list[str] = []
    seen_keys: set[str] = set()
    for ln in raw_lines[1:]:
        human = _humanize_line(ln)
        key = _dedup_key(human)
        if not human or key in seen_keys:
            continue
        seen_keys.add(key)
        body_lines.append(f"- {human}")
    if not body_lines:
        return _humanize_line(heading)
    return f"{heading}\n" + "\n".join(body_lines)


def _build_directions_synthesis(hits: list[SearchHit]) -> str | None:
    """Combines address (location_and_contact.txt) + transit (transportation.txt) cleanly."""
    addr_lines: list[str] = []
    bus_lines: list[str] = []
    shuttle_lines: list[str] = []
    transit_lines: list[str] = []

    for hit in hits:
        sf = hit.chunk.source_file
        raw_lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
        if sf == "location_and_contact.txt":
            in_addr = False
            for ln in raw_lines:
                if ln.lower().startswith("official address"):
                    in_addr = True
                    continue
                if in_addr:
                    if ln.endswith(":"):
                        break
                    addr_lines.append(ln)
        elif sf == "transportation.txt":
            for ln in raw_lines:
                low = ln.lower()
                if low.startswith(("additional details", "bus fleet", "bidadi shuttle service")):
                    continue
                cleaned = _EDITORIAL_PARENS_RE.sub("", _strip_prefix(ln)).strip()
                cleaned = re.sub(r"\s{2,}", " ", cleaned)
                if not cleaned:
                    continue
                if "shuttle" in low and cleaned not in shuttle_lines:
                    shuttle_lines.append(cleaned)
                elif any(k in low for k in ("train", "ksrtc", "bmtc", "public transit")):
                    if cleaned not in transit_lines:
                        transit_lines.append(cleaned)
                elif any(
                    k in low
                    for k in ("eight routes", "50 km", "ramanagara", "jayanagar", "kengeri", "rajajinagar")
                ):
                    if cleaned not in bus_lines:
                        bus_lines.append(cleaned)

    if not (addr_lines or bus_lines or shuttle_lines or transit_lines):
        return None

    sections: list[str] = []
    if addr_lines:
        clean_addr = ", ".join(ln.rstrip(" ,.") for ln in addr_lines if ln.strip())
        sections.append("**Campus Address**\n" + clean_addr + ".")
    travel_bullets: list[str] = []
    if bus_lines:
        travel_bullets.append("- **College Bus:** " + " ".join(bus_lines))
    if shuttle_lines:
        travel_bullets.append("- **Bidadi Shuttle:** " + " ".join(shuttle_lines))
    if transit_lines:
        travel_bullets.append("- **Public Transit:** " + " ".join(transit_lines))
    if travel_bullets:
        sections.append("**How to Get There**\n" + "\n".join(travel_bullets))
    return "\n\n".join(sections)


def build_retrieval_only_answer(question: str, hits: list[SearchHit]) -> str:
    """Returns concise, friendly, human-sounding lines answering the user's specific question."""
    if not hits:
        return (
            "I don't have information on that right now.\n\n"
            "Please check https://aiems.edu.in/ or contact **+91 9036568150 / +91 9141201831** "
            "or **principal@aiems.edu.in**."
        )

    focus_terms = _tokenize_focus(question)
    q_lower = question.lower()

    if any(
        p in q_lower
        for p in ("how to reach", "how do i reach", "how can i reach", "how to get to", "how to go to", "way to", "directions", "commute")
    ) or ({"directions", "transport"}.issubset(set(focus_terms)) and "location" in focus_terms):
        combined = _build_directions_synthesis(hits)
        if combined:
            return combined

    # Recognize B.E. branch names AND "engineering"/"engg" as undergraduate B.E. intent
    _be_branch_aliases = (
        r"\b(cse|ise|ece|aiml|ai\s*&\s*ml|mech|mechanical|civil|"
        r"computer science|information science|electronics|engineering|engg)\b"
    )
    wants_mtech = "mtech" in q_lower or "m.tech" in q_lower or "vlsi" in q_lower
    wants_diploma = "diploma" in q_lower or "polytechnic" in q_lower or "poly " in q_lower
    wants_mba = any(
        w in q_lower for w in ("mba", "pgcet", "kmat", "marketing", "finance", "business analytics")
    )
    wants_be = bool(
        re.search(r"\bb\.?\s?e\.?\b|\bbtech\b|\bb\.?\s?tech\b|\bundergrad|\bkcet\b|\bcomedk\b", q_lower)
    ) or (
        bool(re.search(_be_branch_aliases, q_lower))
        and not wants_mtech
        and not wants_diploma
        and not wants_mba
    )
    wants_girls = "girl" in q_lower or "women" in q_lower or "female" in q_lower
    wants_boys = "boy" in q_lower or "men" in q_lower or "male" in q_lower

    is_specific_fact = any(
        k in q_lower
        for k in (
            "fee", "code", "intake", "timing", "time", "who is", "principal",
            "librarian", "naac", "grade", "area", "acre", "established", "when",
            "email", "phone", "number", "director", "hod", "where", "located", "address",
        )
    )
    if any(k in q_lower for k in ("where", "located", "address")) and "fee" not in q_lower:
        is_specific_fact = False

    best_section_block: list[str] | None = None
    best_section_score = 0.0
    if not is_specific_fact or any(k in q_lower for k in ("where", "located", "address", "routes", "rules")):
        for hit_rank, hit in enumerate(hits[:4]):
            lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
            for idx, ln in enumerate(lines):
                if not ln.endswith(":"):
                    continue
                low = ln.lower()
                toks = set(re.findall(r"[a-z0-9]+", low))
                matches = sum(1 for t in focus_terms if _term_in_text(t, low, toks))
                if matches == 0:
                    continue
                if wants_girls and "boy" in low and "girl" not in low:
                    continue
                if wants_boys and "girl" in low and "boy" not in low:
                    continue
                score = matches * 2.0 + hit.score - hit_rank * 0.1
                if score > best_section_score:
                    best_section_score = score
                    best_section_block = _extract_section_block(lines, idx, max_lines=10)

    if best_section_block and not is_specific_fact and (
        _is_broad_query(question, focus_terms)
        or any(k in q_lower for k in ("routes", "rules"))
    ):
        heading = best_section_block[0]
        collected = list(best_section_block)
        if any(k in q_lower for k in ("rules", "routes")):
            for hit in hits:
                lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
                if lines and lines[0] == heading:
                    for extra in lines[1:]:
                        if extra not in collected and not (
                            extra.endswith(":") and not extra.startswith("- ")
                        ):
                            collected.append(extra)
        return _format_section_conversational(collected[:10])

    # Score individual lines across top hits and deduplicate aggressively
    scored_lines: list[tuple[float, int, str, str, str]] = []
    seen_dedup_keys: set[str] = set()

    for hit_rank, hit in enumerate(hits[:5]):
        lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
        for idx, ln in enumerate(lines):
            stripped = _strip_prefix(ln)
            key = stripped.lower()
            dedup = _dedup_key(ln)
            if not dedup or dedup in seen_dedup_keys:
                continue
            toks = set(re.findall(r"[a-z0-9]+", key))

            if key.startswith("note: verify live figures"):
                continue
            if stripped.startswith("[") and "](" in stripped:
                continue
            if stripped.endswith(":"):
                continue
            if "placement" in q_lower and not any(w in q_lower for w in ("bus", "transport", "shuttle")):
                if "bus" in key or "transport" in key or "shuttle" in key:
                    continue

            if "fee" in q_lower and not any(w in key for w in ("fee", "fees", "rs ", "₹", "tuition")):
                continue
            if "intake" in q_lower and "intake" not in key:
                continue
            if "code" in q_lower and "code" not in key and not re.search(r"\b(e168|e203|b117)\b", key):
                continue
            if "timing" in q_lower and not any(w in key for w in ("am", "pm", "timing")):
                continue

            if wants_girls and "boys' hostel" in key and "girls'" not in key:
                continue
            if wants_boys and "girls' hostel" in key and "boys'" not in key:
                continue
            if "fee" in q_lower:
                if wants_be and not wants_mba and "mba" in key and "b.e" not in key:
                    continue
                if wants_mba and not wants_be and re.search(r"\bb\.?\s?e\.?\b", key) and "mba" not in key:
                    continue
                if wants_diploma and ("mba" in key or re.search(r"\bb\.?\s?e\.?\b", key)) and "diploma" not in key and "polytechnic" not in key:
                    continue
                if wants_mtech and ("mba" in key or re.search(r"\bb\.?\s?e\.?\b", key)) and "m.tech" not in key:
                    continue

            term_hits = sum(1 for t in focus_terms if _term_in_text(t, key, toks))
            if focus_terms and term_hits == 0:
                continue

            score = term_hits * 2.5 + hit.score * 1.2 - hit_rank * 0.12

            if wants_be and re.search(r"\bb\.?\s?e\.?\b", key):
                score += 2.2
            if wants_mba and "mba" in key:
                score += 2.2
            if wants_mtech and "m.tech" in key:
                score += 2.2
            if wants_diploma and ("diploma" in key or "polytechnic" in key):
                score += 2.2
            if "fee" in q_lower and ("rs " in key or "₹" in key or "fee" in key):
                score += 2.2
            if "code" in q_lower and re.search(r"\b(e168|e203|b117)\b", key):
                score += 2.5
            if "naac" in q_lower and "b++" in key:
                score += 2.5
            if "timing" in q_lower and ("am" in key or "pm" in key):
                score += 2.5
            if "who is" in q_lower and ":" in stripped:
                score += 1.5
            if key.startswith("mba ") and wants_be and not wants_mba:
                score -= 3.0
            if key.startswith("b.e. ") and wants_mba and not wants_be:
                score -= 3.0

            if ":" in stripped:
                score += 0.4
            if "rs " in key and ("fee" in q_lower or "salary" in q_lower or "package" in q_lower):
                score += 1.8
            if "rs " not in key and "fee" in q_lower and "policy" in key:
                score -= 1.5

            seen_dedup_keys.add(dedup)
            scored_lines.append((score, idx, ln, hit.chunk.title, hit.chunk.source_file))

    scored_lines.sort(key=lambda item: item[0], reverse=True)

    if scored_lines:
        top_score = scored_lines[0][0]
        top_source_file = scored_lines[0][4]
        max_lines = 2 if is_specific_fact else 5
        if "principal" in q_lower or "fee" in q_lower or "code" in q_lower or "timing" in q_lower:
            max_lines = 2

        selected: list[str] = []
        selected_keys: set[str] = set()
        for sc, _, ln, _, src_file in scored_lines:
            if is_specific_fact and len(selected) > 0 and src_file != top_source_file:
                continue
            if len(selected) == 0 or (len(selected) < max_lines and sc >= top_score - 1.35):
                human = _humanize_line(ln)
                hkey = _dedup_key(human)
                if not human or hkey in selected_keys:
                    continue
                # Avoid stating the 27+ MoUs fact twice using slightly different wording
                if "mou" in hkey and "27" in hkey and any("mou" in k and "27" in k for k in selected_keys):
                    continue
                selected_keys.add(hkey)
                selected.append(human)

        if len(selected) == 1:
            answer = selected[0]
            _specific_branch = (
                r"\b(cse|ise|ece|aiml|ai\s*&\s*ml|mech|mechanical|civil|"
                r"computer science|information science|electronics)\b"
            )
            if (
                "fee" in q_lower
                and wants_be
                and "1,21,610" in answer
                and re.search(_specific_branch, q_lower)
            ):
                return (
                    f"{answer}\n"
                    "Separate branch-wise fee details aren't listed here, so please confirm with admissions at +91 9036568150 or +91 9141201831."
                )
            return answer

        # Separate 2 short facts with a clean paragraph break; use crisp unnumbered bullets for 3+
        if len(selected) == 2:
            return "\n\n".join(selected)
        return "\n".join(f"- {s}" for s in selected)

    if "fee" in q_lower and (wants_diploma or wants_mtech):
        degree = "Diploma / Polytechnic" if wants_diploma else "M.Tech"
        return (
            f"The exact {degree} fee isn't available here.\n"
            "Please confirm directly with the AIEMS admissions office (+91 9036568150 / +91 9141201831"
            + (" or +91 9141201834 for Polytechnic)." if wants_diploma else ").")
        )

    clean_fallback = [
        ln.strip()
        for ln in hits[0].chunk.text.splitlines()
        if ln.strip() and not (ln.strip().startswith("[") and "](" in ln)
    ]
    return _humanize_line(clean_fallback[0] if clean_fallback else hits[0].chunk.text.strip())


def _format_context(hits: list[SearchHit], kb_reference: str = "") -> str:
    blocks = []
    if hits:
        blocks.append("### Top Retrieved Excerpts (FAISS Hybrid Search)")
        for i, hit in enumerate(hits, start=1):
            blocks.append(
                f"[Source {i}: {hit.chunk.title} ({hit.chunk.source_file})]\n{hit.chunk.text}"
            )
    if kb_reference:
        blocks.append(
            "### Complete Verified AIEMS Reference (Use if needed to connect facts across documents)\n"
            + kb_reference
        )
    return "\n\n".join(blocks)


async def generate_llm_answer(
    question: str,
    hits: list[SearchHit],
    settings: Settings,
    history: list[dict[str, str]] | None = None,
    language: str = "en",
    kb_reference: str = "",
) -> tuple[str, str]:
    """Generates a concise, friendly, strictly grounded answer."""
    provider = settings.llm_provider.strip().lower()
    if provider == "retrieval_only" or not settings.llm_api_key.strip():
        return build_retrieval_only_answer(question, hits), "retrieval_only"

    history_block = ""
    if history:
        recent = history[-6:]
        lines = [f"{m.get('role', 'user').title()}: {m.get('content', '')[:300]}" for m in recent]
        history_block = "Recent conversation:\n" + "\n".join(lines) + "\n\n"

    lang_instruction = ""
    if language == "kn":
        lang_instruction = (
            "Reply naturally in Kannada script while keeping phone numbers, codes, fees, emails, and URLs exact. "
            "Break longer replies into short lines and bullet points ('- ') with blank lines between sections — "
            "for contacts, put name, phone, email, and website on separate bullets instead of one long paragraph.\n"
        )
    elif language == "hi":
        lang_instruction = "Reply naturally in Hindi (Devanagari script) while keeping phone numbers, codes, fees, and URLs exact.\n"
    elif language == "both":
        lang_instruction = "Reply first in English, then add a Kannada translation section, keeping all numbers/codes/URLs exact.\n"

    context = _format_context(hits, kb_reference=kb_reference)
    user_prompt = (
        f"{history_block}"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        f"{lang_instruction}"
        "Give a clear, smart, directly helpful answer tailored to the exact question."
    )

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            if provider == "openai_compatible":
                url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
                response = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                    json={
                        "model": settings.llm_model,
                        "temperature": 0.1,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()
                if content:
                    return content, "llm"

            elif provider == "gemini":
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{settings.llm_model}:generateContent"
                )
                response = await client.post(
                    url,
                    headers={"x-goog-api-key": settings.llm_api_key},
                    json={
                        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                    },
                )
                response.raise_for_status()
                data = response.json()
                content = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if content:
                    return content, "llm"
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "LLM provider '%s' returned HTTP %s, falling back to retrieval_only.",
            provider,
            exc.response.status_code,
        )
    except Exception as exc:
        logger.warning(
            "LLM provider '%s' failed (%s), falling back to retrieval_only.",
            provider,
            type(exc).__name__,
        )

    return build_retrieval_only_answer(question, hits), "retrieval_only"


async def stream_gemini_answer(
    question: str,
    hits: list[SearchHit],
    settings: Settings,
    history: list[dict[str, str]] | None = None,
    language: str = "en",
    kb_reference: str = "",
) -> AsyncIterator[str]:
    """True SSE token streaming from Gemini's streamGenerateContent endpoint."""
    history_block = ""
    if history:
        recent = history[-6:]
        lines = [f"{m.get('role', 'user').title()}: {m.get('content', '')[:300]}" for m in recent]
        history_block = "Recent conversation:\n" + "\n".join(lines) + "\n\n"

    lang_instruction = ""
    if language == "kn":
        lang_instruction = (
            "Reply naturally in Kannada script while keeping phone numbers, codes, fees, emails, and URLs exact. "
            "Break longer replies into short lines and bullet points ('- ') with blank lines between sections — "
            "for contacts, put name, phone, email, and website on separate bullets instead of one long paragraph.\n"
        )
    elif language == "hi":
        lang_instruction = "Reply naturally in Hindi (Devanagari script) while keeping phone numbers, codes, fees, and URLs exact.\n"
    elif language == "both":
        lang_instruction = "Reply first in English, then add a Kannada translation section, keeping all numbers/codes/URLs exact.\n"

    context = _format_context(hits, kb_reference=kb_reference)
    user_prompt = (
        f"{history_block}"
        f"Context:\n{context}\n\n"
        f"Question: {question}\n\n"
        f"{lang_instruction}"
        "Give a clear, smart, directly helpful answer tailored to the exact question."
    )
    models_to_try = [settings.llm_model]
    if settings.llm_model != "gemini-3.5-flash-lite":
        models_to_try.append("gemini-3.5-flash-lite")

    async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=4.0, read=10.0)) as client:
        for idx, model_id in enumerate(models_to_try):
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_id}:streamGenerateContent?alt=sse"
            )
            emitted_any = False
            try:
                async with client.stream(
                    "POST",
                    url,
                    headers={"x-goog-api-key": settings.llm_api_key},
                    json={
                        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                    },
                ) as response:
                    response.raise_for_status()
                    async for raw_line in response.aiter_lines():
                        if not raw_line.startswith("data:"):
                            continue
                        payload_str = raw_line[5:].strip()
                        if not payload_str or payload_str == "[DONE]":
                            continue
                        try:
                            data = json.loads(payload_str)
                            parts = data["candidates"][0]["content"]["parts"]
                            chunk_text = "".join(p.get("text", "") for p in parts)
                            if chunk_text:
                                emitted_any = True
                                yield chunk_text
                        except (KeyError, IndexError, ValueError):
                            continue
                if emitted_any:
                    return
            except Exception as exc:
                logger.warning(
                    "Gemini stream (%s) failed (%s)%s.",
                    model_id,
                    type(exc).__name__,
                    "; trying fallback" if idx + 1 < len(models_to_try) else "",
                )
                if emitted_any:
                    return
        raise RuntimeError("All Gemini stream attempts timed out or failed.")


def _polish_answer_locally(raw_answer: str) -> str:
    """Deterministic cleanup turning rough admin notes into clean, student-friendly prose/bullets."""
    text = raw_answer.strip()
    if not text:
        return text

    # Preserve already well-structured answers that use markdown headings/bullets
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if any(ln.startswith(("- ", "• ", "**")) for ln in lines):
        cleaned_lines: list[str] = []
        for ln in lines:
            if ln.startswith("• "):
                ln = "- " + ln[2:].strip()
            ln = re.sub(r"[ \t]{2,}", " ", ln)
            cleaned_lines.append(ln)
        return "\n".join(cleaned_lines)

    # Split semicolon/pipe/newline-separated rough points into clean bullets
    parts: list[str] = []
    for ln in lines:
        sub_parts = [p.strip() for p in re.split(r"\s*[;|]\s*", ln) if p.strip()]
        parts.extend(sub_parts)

    def _clean_sentence(s: str) -> str:
        s = re.sub(r"^(?:[-•*]\s+|\d+[.)]\s+)+", "", s).strip()
        s = re.sub(r"[ \t]{2,}", " ", s)
        s = s.replace(" ,", ",").replace(" .", ".").replace(" ;", ";")
        if s and s[0].islower() and not s.startswith(("http://", "https://")):
            s = s[0].upper() + s[1:]
        if s and s[-1] not in ".?!:":
            s += "."
        return s

    if len(parts) == 1:
        return _clean_sentence(parts[0])
    return "\n".join(f"- {_clean_sentence(p)}" for p in parts)


async def polish_admin_answer(
    question_triggers: str,
    raw_answer: str,
    settings: Settings,
) -> tuple[str, bool]:
    """Rewrites a rough manual admin answer into a polished, presentable AURA reply.

    Returns (formatted_answer, used_ai). Always preserves every exact fact, number,
    date, fee, phone number, email, and URL; falls back cleanly to local cleanup when
    no LLM API key is configured or the provider fails.
    """
    cleaned_raw = raw_answer.strip()
    if not cleaned_raw:
        return cleaned_raw, False

    provider = settings.llm_provider.strip().lower()
    if provider != "gemini" or not settings.llm_api_key.strip():
        return _polish_answer_locally(cleaned_raw), False

    system_prompt = (
        "You are an editor for AURA, the official AI assistant of AIEMS Bengaluru. "
        "Rewrite the admin's rough draft answer into clear, warm, polished, student-friendly "
        "English ready to display inside a chat bubble. Keep short single facts as 1-2 crisp "
        "sentences; format multi-part details using a short **bold heading** and '- ' bullets. "
        "STRICT RULES: Preserve EVERY exact fact, number, amount, date, timing, name, phone "
        "number, email, and URL verbatim. Do NOT add new facts, assumptions, greetings like "
        "'Sure!', or meta-commentary. Output ONLY the polished reply."
    )
    user_prompt = (
        f"Question topic(s): {question_triggers.strip()}\n"
        f"Admin rough note:\n{cleaned_raw}\n\n"
        "Polished student-facing reply:"
    )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.llm_model}:generateContent"
            )
            response = await client.post(
                url,
                headers={"x-goog-api-key": settings.llm_api_key},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                },
            )
            response.raise_for_status()
            data = response.json()
            polished = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            if polished:
                return polished, True
    except Exception as exc:
        logger.warning(
            "Admin QA polish via Gemini failed (%s); using local cleanup.",
            type(exc).__name__,
        )

    return _polish_answer_locally(cleaned_raw), False


async def translate_custom_answer(
    answer: str,
    settings: Settings,
    language: str,
) -> str | None:
    """Translates a verified custom Q&A answer cleanly via Gemini when requested in kn/hi/both."""
    provider = settings.llm_provider.strip().lower()
    if provider != "gemini" or not settings.llm_api_key.strip() or language == "en":
        return None

    target_desc = {
        "kn": "natural Kannada script",
        "hi": "natural Hindi (Devanagari script)",
        "both": "English first, then a '**ಕನ್ನಡ:**' Kannada translation section",
    }.get(language)
    if not target_desc:
        return None

    prompt = (
        f"Translate the following verified college notice into {target_desc}. "
        "Keep every phone number, email, URL, fee, date, and code exact. Keep clean bullet formatting.\n\n"
        f"{answer}"
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.llm_model}:generateContent"
            )
            response = await client.post(
                url,
                headers={"x-goog-api-key": settings.llm_api_key},
                json={
                    "system_instruction": {
                        "parts": [{"text": "You are a precise bilingual translator. Output only the translated reply."}]
                    },
                    "contents": [{"parts": [{"text": prompt}]}],
                },
            )
            response.raise_for_status()
            data = response.json()
            translated = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return translated or None
    except Exception:
        return None

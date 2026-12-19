import logging
import re

import httpx

from app.core.config import Settings
from app.rag.query_normalizer import normalize_query
from app.rag.vectorstore import SearchHit

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are AURA (AIEMS Unified Retrieval Assistant), the official AI assistant for "
    "Amruta Institute of Engineering and Management Sciences (AIEMS), Bengaluru. Answer ONLY "
    "the user's specific question using the provided verified context excerpts — do NOT add "
    "unrelated extra information. Be concise, direct, and accurate. Never invent fees, "
    "placement statistics, dates, phone numbers, or faculty names. If the context does not "
    "contain the answer, say so clearly and direct the student to https://aiems.edu.in/ or "
    "principal@aiems.edu.in."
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


def _tokenize_focus(text: str) -> list[str]:
    normalized = normalize_query(text)
    raw = re.findall(r"[a-z0-9.]+", normalized.lower())
    # Deduplicate while preserving order
    seen: set[str] = set()
    out: list[str] = []
    for tok in raw:
        clean = tok.strip(".")
        if not clean or clean in _QUESTION_NOISE or clean in seen:
            continue
        # Keep short domain tokens like "be", "ce", "me", "ec", "cs" when meaningful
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
    if len(term) >= 4 and any(t.startswith(term[:4]) or term.startswith(t[:4]) for t in tokens_set if len(t) >= 4):
        return True
    return len(term) >= 3 and term in text_lower


def _extract_section_block(lines: list[str], start_idx: int, max_lines: int = 10) -> list[str]:
    """When the best matching line is a section header (ends with ':'), return only its block."""
    block = [lines[start_idx]]
    for ln in lines[start_idx + 1 :]:
        if not ln.strip():
            break
        # Stop before a new top-level section header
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
    # Asking for lists like "what courses", "which bus routes", "hostel rules", "recruiters"
    plural_list_terms = {"courses", "programs", "programmes", "departments", "branches", "rules", "routes", "recruiters", "scholarships", "mission", "facilities", "practices", "address", "located", "location", "contact"}
    return any(t in plural_list_terms for t in focus_terms)


def build_retrieval_only_answer(question: str, hits: list[SearchHit]) -> str:
    """Returns ONLY the exact verified lines answering the user's specific question."""
    if not hits:
        return (
            "I don't have verified information in AURA's AIEMS knowledge base to answer that "
            "question accurately.\n\n"
            "Please check https://aiems.edu.in/ or contact **+91 9036568150 / +91 9141201831** "
            "or **principal@aiems.edu.in**."
        )

    focus_terms = _tokenize_focus(question)
    q_lower = question.lower()

    # Recognize B.E. branch names as undergraduate B.E. intent (never mix in MBA fees!)
    _be_branch_aliases = (
        r"\b(cse|ise|ece|aiml|ai\s*&\s*ml|mech|mechanical|civil|"
        r"computer science|information science|electronics)\b"
    )
    wants_mtech = "mtech" in q_lower or "m.tech" in q_lower or "vlsi" in q_lower
    wants_diploma = "diploma" in q_lower or "polytechnic" in q_lower or "poly " in q_lower
    wants_mba = any(w in q_lower for w in ("mba", "pgcet", "kmat", "marketing", "finance", "business analytics"))
    wants_be = (
        bool(re.search(r"\bb\.?\s?e\.?\b|\bbtech\b|\bb\.?\s?tech\b|\bundergrad|\bkcet\b|\bcomedk\b", q_lower))
        or (bool(re.search(_be_branch_aliases, q_lower)) and not wants_mtech and not wants_diploma and not wants_mba)
    )
    wants_girls = "girl" in q_lower or "women" in q_lower or "female" in q_lower
    wants_boys = "boy" in q_lower or "men" in q_lower or "male" in q_lower

    # Check if the question asks for a specific single value (fee, code, intake, timing, person, grade)
    is_specific_fact = any(
        k in q_lower
        for k in ("fee", "code", "intake", "timing", "time", "who is", "principal", "librarian", "naac", "grade", "area", "acre", "established", "when", "email", "phone", "number", "director", "hod", "where", "located", "address")
    )
    if any(k in q_lower for k in ("where", "located", "address")) and "fee" not in q_lower:
        is_specific_fact = False

    # First check if a section heading inside the top hits directly matches the question
    # (e.g. "Girls' Hostel Rules:", "Official Address:", "Bus Fleet & Routes:")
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
                # Avoid cross-matching girls vs boys section headers
                if wants_girls and "boy" in low and "girl" not in low:
                    continue
                if wants_boys and "girl" in low and "boy" not in low:
                    continue
                score = matches * 2.0 + hit.score - hit_rank * 0.1
                if score > best_section_score:
                    best_section_score = score
                    best_section_block = _extract_section_block(lines, idx, max_lines=10)

    # Keep the heading + body block together for matching sections in hits
    if best_section_block and not is_specific_fact and (
        _is_broad_query(question, focus_terms)
        or any(k in q_lower for k in ("routes", "rules"))
    ):
        heading = best_section_block[0]
        collected = list(best_section_block)
        # If the section continues across adjacent chunks in the same file, append continuation bullets
        if any(k in q_lower for k in ("rules", "routes")):
            for hit in hits:
                lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
                if lines and lines[0] == heading:
                    for extra in lines[1:]:
                        if extra not in collected and not (
                            extra.endswith(":") and not extra.startswith("- ")
                        ):
                            collected.append(extra)
        return "\n".join(collected[:10])

    # Otherwise, score EVERY individual line across top retrieved chunks and return ONLY matching lines
    scored_lines: list[tuple[float, int, str, str, str]] = []
    seen_lines: set[str] = set()

    for hit_rank, hit in enumerate(hits[:5]):
        lines = [ln.strip() for ln in hit.chunk.text.splitlines() if ln.strip()]
        for idx, ln in enumerate(lines):
            key = ln.lower()
            if key in seen_lines:
                continue
            toks = set(re.findall(r"[a-z0-9]+", key))

            # Never emit pure boilerplate or empty headings as standalone answer lines
            if key.startswith("note: verify live figures"):
                continue
            if ln.endswith(":"):
                continue

            # For specific single-metric questions, keep ONLY lines that actually mention that metric
            if "fee" in q_lower and not any(w in key for w in ("fee", "fees", "rs ", "₹", "tuition")):
                continue
            if "intake" in q_lower and "intake" not in key:
                continue
            if "code" in q_lower and "code" not in key and not re.search(r"\b(e168|e203|b117)\b", key):
                continue
            if "timing" in q_lower and not any(w in key for w in ("am", "pm", "timing")):
                continue

            # Negative filters for crisp specificity (never cross-leak degrees or hostels!)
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

            # Score exact term coverage
            term_hits = sum(1 for t in focus_terms if _term_in_text(t, key, toks))
            if focus_terms and term_hits == 0:
                continue

            score = term_hits * 2.5 + hit.score * 1.2 - hit_rank * 0.12

            # Strong degree/entity precision bonuses (so "B.E. fee" returns Rs 1,21,610!)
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
            if "who is" in q_lower and ":" in ln:
                score += 1.5
            if key.startswith("mba ") and wants_be and not wants_mba:
                score -= 3.0
            if key.startswith("b.e. ") and wants_mba and not wants_be:
                score -= 3.0

            # Prefer actual fact lines containing numbers, colons, or bullet data over generic mentions
            if ":" in ln:
                score += 0.4
            if "rs " in key and ("fee" in q_lower or "salary" in q_lower or "package" in q_lower):
                score += 1.8
            if "rs " not in key and "fee" in q_lower and "policy" in key:
                score -= 1.5

            seen_lines.add(key)
            scored_lines.append((score, idx, ln, hit.chunk.title, hit.chunk.source_file))

    scored_lines.sort(key=lambda item: item[0], reverse=True)

    if scored_lines:
        top_score = scored_lines[0][0]
        top_source_file = scored_lines[0][4]
        max_lines = 2 if is_specific_fact else 6
        if "principal" in q_lower or "fee" in q_lower or "code" in q_lower or "timing" in q_lower:
            max_lines = 2
        if any(k in q_lower for k in ("naac grade", "comedk code", "kcet code", "pgcet code", "b.e. fee", "mba fee", "cse intake", "aiml intake", "library timing")):
            max_lines = 2

        selected: list[str] = []
        for sc, _, ln, _, src_file in scored_lines:
            # Stay within the primary matching document for specific single-topic questions
            # (prevents library timings from pulling Bidadi shuttle timings!)
            if is_specific_fact and len(selected) > 0 and src_file != top_source_file:
                continue
            if len(selected) == 0 or (len(selected) < max_lines and sc >= top_score - 1.35):
                clean_ln = ln.lstrip("-• ").strip()
                selected.append(f"- {clean_ln}" if len(selected) > 0 or max_lines > 2 else clean_ln)

        if len(selected) == 1:
            answer = selected[0].lstrip("- ").strip()
            if (
                "fee" in q_lower
                and wants_be
                and "rs 1,21,610" in answer.lower()
                and re.search(_be_branch_aliases, q_lower)
            ):
                return (
                    f"{answer}\n"
                    "Note: Separate branch-wise fee breakup is not listed in the knowledge base — "
                    "confirm exact fee with admissions at +91 9036568150 / +91 9141201831."
                )
            return answer
        return "\n".join(selected)

    # Also avoid falling back to a wrong degree's fee (e.g. Diploma/M.Tech fee not in KB)
    if "fee" in q_lower and (wants_diploma or wants_mtech):
        degree = "Diploma / Polytechnic" if wants_diploma else "M.Tech"
        return (
            f"The exact {degree} fee structure is not listed in AURA's verified knowledge base.\n"
            "Please confirm directly with the AIEMS admissions office (+91 9036568150 / +91 9141201831"
            + (" or +91 9141201834 for Polytechnic)." if wants_diploma else ").")
        )

    # Fallback: return the single cleanest top chunk (NEVER append extra unrelated chunks!)
    return hits[0].chunk.text.strip()


def _format_context(hits: list[SearchHit]) -> str:
    blocks = []
    for i, hit in enumerate(hits, start=1):
        blocks.append(
            f"[Source {i}: {hit.chunk.title} ({hit.chunk.source_file})]\n{hit.chunk.text}"
        )
    return "\n\n".join(blocks)


async def generate_llm_answer(
    question: str,
    hits: list[SearchHit],
    settings: Settings,
    history: list[dict[str, str]] | None = None,
) -> tuple[str, str]:
    """Generates a concise, strictly grounded answer using configured LLM or retrieval_only."""
    provider = settings.llm_provider.strip().lower()
    if provider == "retrieval_only" or not settings.llm_api_key.strip():
        return build_retrieval_only_answer(question, hits), "retrieval_only"

    history_block = ""
    if history:
        recent = history[-6:]
        lines = [f"{m.get('role', 'user').title()}: {m.get('content', '')[:300]}" for m in recent]
        history_block = "Recent conversation:\n" + "\n".join(lines) + "\n\n"

    context = _format_context(hits)
    user_prompt = (
        f"{history_block}"
        f"Verified AIEMS Context:\n{context}\n\n"
        f"Student Question: {question}\n\n"
        "Answer ONLY this specific question concisely using ONLY the verified context above. "
        "Do NOT include unrelated extra details."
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
                    params={"key": settings.llm_api_key},
                    json={
                        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                        "contents": [{"parts": [{"text": user_prompt}]}],
                        "generationConfig": {"temperature": 0.1},
                    },
                )
                response.raise_for_status()
                data = response.json()
                content = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if content:
                    return content, "llm"
    except Exception as exc:
        logger.warning("LLM provider '%s' failed, falling back to retrieval_only: %s", provider, exc)

    return build_retrieval_only_answer(question, hits), "retrieval_only"

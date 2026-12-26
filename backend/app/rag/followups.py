"""Generates contextual follow-up (related) questions for each AURA reply."""

import re

from app.rag.vectorstore import SearchHit

_TOPIC_FOLLOWUPS: dict[str, list[tuple[str, str]]] = {
    "be_fees": [
        ("What is the KCET and COMEDK code?", r"\b(kcet|comedk|code)\b"),
        ("What scholarships are available?", r"\bscholarship|ssp|nsp\b"),
        ("What is the B.E. intake for each branch?", r"\bintake|seats\b"),
        ("How do I apply for B.E. admission?", r"\bapply|admission route|quota\b"),
    ],
    "mba_fees": [
        ("What is the PGCET code for MBA?", r"\bpgcet|code\b"),
        ("What specialisations are offered in MBA?", r"\bspecialis|marketing|analytics\b"),
        ("What is the MBA intake?", r"\bintake|seats\b"),
        ("What scholarships are available?", r"\bscholarship|ssp|nsp\b"),
    ],
    "admissions": [
        ("What was the CSE KCET cutoff rank?", r"\bcutoff|cut-?off|rank\b"),
        ("What is the B.E. eligibility criteria?", r"\beligib|criteria|marks\b"),
        ("What are my options for a 2 lakh rank?", r"\b2 lakh|200000|other options\b"),
        ("What is the B.E. fee?", r"\bb\.?e\.?\s*fee|engineering fee\b"),
        ("What scholarships are available?", r"\bscholarship|ssp|nsp\b"),
    ],
    "courses": [
        ("What is the fee for engineering?", r"\bfee|fees|cost\b"),
        ("What is the CSE and AIML intake?", r"\bintake|seats\b"),
        ("What PG and Diploma programmes are offered?", r"\bdiploma|m\.?tech|mba\b"),
        ("How do I apply for admission?", r"\badmission|apply\b"),
    ],
    "hostel_girls": [
        ("What are the boys hostel rules?", r"\bboys?\b"),
        ("What is the hostel capacity and room sharing?", r"\bcapacity|sharing|rooms?\b"),
        ("What are the general hostel do's and don'ts?", r"\bdo'?s|don'?ts|ragging|cooking\b"),
        ("What bus routes are available?", r"\bbus|transport|shuttle\b"),
    ],
    "hostel_boys": [
        ("What are the girls hostel rules?", r"\bgirls?\b"),
        ("What is the hostel capacity and room sharing?", r"\bcapacity|sharing|rooms?\b"),
        ("What are the general hostel do's and don'ts?", r"\bdo'?s|don'?ts|ragging|cooking\b"),
        ("What bus routes are available?", r"\bbus|transport|shuttle\b"),
    ],
    "hostel": [
        ("What are the girls hostel rules?", r"\bgirls?\b"),
        ("What are the boys hostel rules?", r"\bboys?\b"),
        ("What facilities are in the hostel rooms?", r"\brooms?|bed|sharing|capacity\b"),
        ("What bus routes are available?", r"\bbus|transport|shuttle\b"),
    ],
    "library": [
        ("What are the library timings?", r"\btiming|hours?|open\b"),
        ("Who is the librarian?", r"\blibrarian\b"),
        ("What e-books and e-journals are available?", r"\be-?book|e-?journal|ndli|nptel\b"),
        ("How many books are in the library?", r"\bvolumes|titles|collection|how many\b"),
    ],
    "transportation": [
        ("Is there a shuttle from Bidadi?", r"\bshuttle|bidadi cross\b"),
        ("Where is AIEMS located?", r"\blocated|location|address\b"),
        ("What hostel facilities are available?", r"\bhostel\b"),
        ("How can I contact AIEMS?", r"\bcontact|phone|email\b"),
    ],
    "placements": [
        ("Who is the director of placements?", r"\bdirector|john bruno|who\b"),
        ("Which recruiters visited in 2025?", r"\brecruiter|companies|tcs|infosys\b"),
        ("What skill training programmes are offered?", r"\bskill|training|path2math|java\b"),
        ("What placement packages are reported?", r"\bpackage|lpa|salary\b"),
    ],
    "contact": [
        ("Where is AIEMS located?", r"\blocated|location|address\b"),
        ("Who is the principal?", r"\bprincipal\b"),
        ("What is the Diploma admission contact?", r"\bdiploma|polytechnic\b"),
        ("How do I apply for admission?", r"\badmission|apply\b"),
    ],
    "about": [
        ("What is the NAAC grade?", r"\bnaac|grade|accreditation\b"),
        ("Who is the principal?", r"\bprincipal\b"),
        ("What courses does AIEMS offer?", r"\bcourses?|programs?|programmes?\b"),
        ("Where is AIEMS located?", r"\blocated|location|address\b"),
    ],
    "fallback": [
        ("What courses does AIEMS offer?", r"$^"),
        ("What is the fee for engineering?", r"$^"),
        ("How can I contact AIEMS?", r"$^"),
    ],
}


def _detect_topic_bucket(question: str, hits: list[SearchHit]) -> str:
    if not hits:
        return "fallback"

    q_low = question.lower()
    if "fee" in q_low or "fees" in q_low or "cost" in q_low:
        if "mba" in q_low:
            return "mba_fees"
        if not any(x in q_low for x in ("diploma", "polytechnic", "mtech", "m.tech")):
            return "be_fees"
    if "girl" in q_low and "hostel" in q_low:
        return "hostel_girls"
    if "boy" in q_low and "hostel" in q_low:
        return "hostel_boys"
    if "hostel" in q_low:
        return "hostel"
    if "library" in q_low or "librarian" in q_low or "opac" in q_low or "koha" in q_low:
        return "library"
    if any(k in q_low for k in ("cutoff", "cut-off", "cut off", "rank", "eligibility", "eligible", "criteria")):
        return "admissions"
    if "bus" in q_low or "transport" in q_low or "shuttle" in q_low or "bus route" in q_low:
        return "transportation"
    if any(k in q_low for k in ("placement", "recruiter", "package", "lpa", "tcs", "infosys")):
        return "placements"

    top_file = hits[0].chunk.source_file.lower()
    if "hostel" in top_file:
        return "hostel"
    if "library" in top_file:
        return "library"
    if "transport" in top_file:
        return "transportation"
    if "placement" in top_file:
        return "placements"
    if "admission" in top_file:
        return "admissions"
    if "courses" in top_file:
        return "courses"
    if "contact" in top_file:
        return "contact"
    return "about"


def build_related_questions(
    question: str,
    hits: list[SearchHit],
    history: list[dict[str, str]] | None = None,
    limit: int = 3,
) -> list[str]:
    """Returns up to `limit` clean follow-up questions not already asked."""
    bucket = _detect_topic_bucket(question, hits)
    candidates = _TOPIC_FOLLOWUPS.get(bucket, _TOPIC_FOLLOWUPS["about"])

    asked_lower = {question.strip().lower()}
    if history:
        for msg in history:
            if msg.get("role") == "user":
                asked_lower.add(msg.get("content", "").strip().lower())

    q_low = question.lower()
    selected: list[str] = []
    for label, skip_pattern in candidates:
        if label.lower() in asked_lower:
            continue
        if skip_pattern != r"$^" and re.search(skip_pattern, q_low):
            continue
        selected.append(label)
        if len(selected) >= limit:
            break

    # Backfill if aggressive filtering left fewer than limit
    if len(selected) < limit:
        for label, _ in candidates:
            if label not in selected and label.lower() not in asked_lower:
                selected.append(label)
            if len(selected) >= limit:
                break

    return selected

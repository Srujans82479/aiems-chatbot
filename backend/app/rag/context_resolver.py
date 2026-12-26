"""Multi-turn conversation context resolver for AURA.

Resolves follow-up questions like:
- "What is the fee for CSE?" -> "intake?"        => "cse intake"
- "What is the fee for CSE?" -> "and mba?"       => "mba fee"
- "Girls hostel rules"       -> "what about boys?" => "boys hostel rules"
- "Who is the librarian?"    -> "his phone?"     => "librarian phone"

When the user switches to a brand-new standalone topic (e.g. "where is the library?"
or "recipe for chocolate cake"), the query is passed through untouched so topic
switching and out-of-scope rejection always stay accurate.
"""

import re

# Pronouns & connector phrases indicating a follow-up referring to the previous turn
_PRONOUN_RE = re.compile(
    r"\b(it|its|it's|that|those|this|these|they|their|them|there|his|her|him|same|above)\b",
    re.IGNORECASE,
)
_FOLLOWUP_START_RE = re.compile(
    r"^(and|also|or|plus|then|what about|wt about|wt abt|what abt|how about|hw about|hw abt|about|for|in|same for|what of)\b",
    re.IGNORECASE,
)

# Domain / entity groups used to detect topic swaps vs slot replacements
_DEGREE_OR_BRANCH: list[tuple[str, str]] = [
    (r"\bm\.?\s?tech\b|\bvlsi\b|\bmt\b", "m.tech"),
    (r"\bdiploma\b|\bpolytechnic\b|\bpoly\b|\bdip\b|\bdplma\b", "diploma"),
    (r"\bmba\b|\bpgcet\b|\bkmat\b", "mba"),
    (r"\baiml\b|\bai\s*&\s*ml\b|\bai\s+ml\b|\bmachine learning\b|\bam\b", "aiml"),
    (r"\bcse\b|\bcs\b|\bcomputer science\b", "cse"),
    (r"\bise\b|\binformation science\b", "ise"),
    (r"\bece\b|\be\s*&\s*c\b|\bec\b|\belectronics\b", "ece"),
    (r"\bmech\b|\bme\b|\bmechanical\b", "mechanical"),
    (r"\bcivil\b|\bce\b|\bciv\b", "civil"),
    (r"\bb\.?\s?e\.?\b|\bbtech\b|\bb\.?\s?tech\b|\bundergrad|\bug\b|\bengineering\b|\bengg\b", "B.E."),
]

_HOSTEL_GENDER: list[tuple[str, str]] = [
    (r"\bgirls?\b|\bwomen\b|\bfemale\b", "girls"),
    (r"\bboys?\b|\bmen\b|\bmale\b", "boys"),
]

_DOMAINS: list[tuple[str, str]] = [
    (r"\blibrarian\b", "librarian"),
    (r"\blibrary\b|\blibry\b|\bopac\b|\bkoha\b|\bbooks?\b", "library"),
    (r"\bhostel\b|\bhstl\b|\bdorm\b|\bwarden\b|\bcurfew\b", "hostel"),
    (r"\btransport\b|\bbus\b|\bbuss\b|\bshuttle\b|\broutes?\b", "transport"),
    (r"\bplacements?\b|\bplcmnts?\b|\brecruiters?\b|\bpackage\b|\bpkg\b|\blpa\b", "placements"),
    (r"\bprincipal\b|\bprncpl\b", "principal"),
    (r"\bscholarships?\b|\bssp\b|\bnsp\b|\bschlrshp\b", "scholarship"),
    (r"\badmissions?\b|\badmsn\b|\bapply\b|\bjoin\b", "admissions"),
    (r"\bnaac\b|\baccreditation\b", "naac"),
    (r"\baddress\b|\blocated\b|\blocation\b|\bellide\b|\byellide\b|ವಿಳಾಸ", "location"),
    (r"\bcourses?\b|\bprograms?\b|\bprogrammes?\b|\bbranches?\b|\bdepartments?\b", "courses"),
]

_METRICS: list[tuple[str, str]] = [
    (r"\bfees?\b|\bfeez\b|\bfeesu\b|\bfeese\b|\bshulka\b|\bshulk\b|\btuition\b|\bcost\b|\bprice\b|ಶುಲ್ಕ", "fee"),
    (r"\bintake\b|\bseats?\b", "intake"),
    (r"\bcodes?\b|\bkcet\b|\bcomedk\b|\bpgcet\b", "code"),
    (r"\brules?\b|\bcurfew\b|\bregulations?\b", "rules"),
    (r"\btimings?\b|\bhours?\b|\bopen\b|\bclose\b|\btime\b|\bsamaya\b|ಸಮಯ", "timings"),
    (r"\bemail\b|\bmail\b", "email"),
    (r"\bphone\b|\bnumber\b|\bcontact\b|\bcall\b|\bsamparka\b|ಸಂಪರ್ಕ", "phone contact"),
    (r"\baddress\b|\blocation\b|\bwhere\b|\bellide\b|\byellide\b|\byelli\b|\belli\b|ವಿಳಾಸ", "location"),
    (r"\bcut\s*-?\s*offs?\b|\branks?\b|\bclosing rank\b", "cutoff"),
    (r"\beligibility\b|\beligib\w*|\bcriteria\b|\bqualif\w*|\bmarks?\b|\bpercentage\b|\barhate\b|ಅರ್ಹತೆ", "eligibility"),
    (r"\bquota\b|\badmission routes?\b", "quota"),
    (r"\bbus routes?\b|\broutes?\b", "bus routes"),
]


def _match_first(patterns: list[tuple[str, str]], text: str) -> str | None:
    for pat, label in patterns:
        if re.search(pat, text, re.IGNORECASE):
            return label
    return None


_STANDALONE_CAMPUS_RE = re.compile(
    r"\b(karnataka|bengaluru|bangalore|bidadi|india|state|autonomous|private|government|govt|"
    r"vtu|aicte|naac|affiliated|approved|parking|ragging|wifi|wi-fi|canteen|dean|hods?|"
    r"principal|scholarships?|hostel|library|transport|bus|shuttle|placements?|"
    r"shulka|shulk|feesu|samparka)\b",
    re.IGNORECASE,
)

_STANDALONE_START_RE = re.compile(
    r"^(is this college|is aiems|does aiems|does this college|is there|are there|"
    r"where is|which state|which city|is it private|is it government|is it autonomous|"
    r"is it vtu|is it aicte|is this vtu|is this aicte|is this naac)\b",
    re.IGNORECASE,
)


def _is_clear_new_topic(current_low: str) -> bool:
    """True when the user wrote a self-contained question targeting a new domain."""
    stripped = current_low.strip()
    # Explicit standalone questions about the college as a whole (even with "this"/"it"/"there")
    if _STANDALONE_START_RE.search(stripped):
        return True
    if _STANDALONE_CAMPUS_RE.search(stripped) and not _FOLLOWUP_START_RE.search(stripped):
        has_degree = _match_first(_DEGREE_OR_BRANCH, stripped) is not None
        if not has_degree:
            return True

    has_pronoun = bool(_PRONOUN_RE.search(current_low))
    if has_pronoun:
        return False
    # If it starts with "and" / "what about" / "also", it's almost always a follow-up
    if _FOLLOWUP_START_RE.search(stripped):
        return False
    # A standalone question naming a domain + metric (or 5+ words naming a new domain) is a topic shift
    words = re.findall(r"[a-z0-9]+", current_low)
    has_domain = _match_first(_DOMAINS, current_low) is not None
    has_degree = _match_first(_DEGREE_OR_BRANCH, current_low) is not None
    has_metric = _match_first(_METRICS, current_low) is not None

    if has_domain and (has_metric or len(words) >= 4):
        return True
    if has_degree and has_metric:
        return True
    # Completely unrelated / long standalone question with no pronoun
    if len(words) >= 5 and not has_metric:
        return True
    return False


def _find_last_user_topic(history: list[dict[str, str]]) -> dict[str, str | None]:
    """Walks backwards through recent user turns to extract active degree/branch, gender, domain, metric."""
    state: dict[str, str | None] = {
        "degree": None,
        "gender": None,
        "domain": None,
        "metric": None,
    }
    user_turns = [m.get("content", "") for m in history if m.get("role") == "user"]
    for text in reversed(user_turns[-5:]):
        low = text.lower()
        if state["degree"] is None:
            state["degree"] = _match_first(_DEGREE_OR_BRANCH, low)
        if state["gender"] is None:
            state["gender"] = _match_first(_HOSTEL_GENDER, low)
        if state["domain"] is None:
            state["domain"] = _match_first(_DOMAINS, low)
        if state["metric"] is None:
            state["metric"] = _match_first(_METRICS, low)
        # Keep scanning backward until we have BOTH an anchor AND a metric
        # (fixes chains like: "fee for cse" -> "for mba?" -> "civil?"!)
        if (state["degree"] or state["domain"]) and state["metric"]:
            break
    return state


def resolve_followup_query(
    question: str, history: list[dict[str, str]] | None = None
) -> tuple[str, bool]:
    """Returns (resolved_query, used_context)."""
    cleaned = question.strip()
    if not history or not cleaned:
        return cleaned, False

    has_user_history = any(m.get("role") == "user" and m.get("content", "").strip() for m in history)
    if not has_user_history:
        return cleaned, False

    low = cleaned.lower()

    # Respect explicit topic switches and unrelated standalone queries
    if _is_clear_new_topic(low):
        return cleaned, False

    prev = _find_last_user_topic(history)
    if not any(prev.values()):
        return cleaned, False

    cur_degree = _match_first(_DEGREE_OR_BRANCH, low)
    cur_gender = _match_first(_HOSTEL_GENDER, low)
    cur_domain = _match_first(_DOMAINS, low)
    cur_metric = _match_first(_METRICS, low)

    words = re.findall(r"[a-z0-9]+", low)
    is_followup = (
        bool(_PRONOUN_RE.search(low))
        or bool(_FOLLOWUP_START_RE.search(low))
        or (len(words) <= 4 and (cur_metric or cur_degree or cur_gender or cur_domain))
    )
    if not is_followup:
        return cleaned, False

    # Case 1: Swapping degree/branch while keeping previous metric ("fee for cse" -> "for mba?" -> "civil?")
    if cur_degree and not cur_metric and prev["metric"]:
        return f"{cur_degree} {prev['metric']}", True

    # Bonus: If user asked "for mba?" right after "fee for cse", keep walking earlier turns cleanly
    # and if the previous turn had a degree switch (no metric) stop only when we hit a metric or new domain.

    # Case 2: Swapping hostel gender while keeping previous domain/metric ("girls hostel rules" -> "and boys?")
    if cur_gender and not cur_domain and prev["domain"] == "hostel":
        metric = cur_metric or prev["metric"] or "rules"
        return f"{cur_gender} hostel {metric}", True

    # Case 3: Asking a new metric about the previous degree/branch ("fee for cse" -> "intake?" / "its code?")
    if cur_metric and not cur_degree and not cur_domain:
        parts: list[str] = []
        if prev["gender"] and prev["domain"] == "hostel":
            parts.append(prev["gender"])
        if prev["domain"]:
            parts.append(prev["domain"])
        elif prev["degree"]:
            parts.append(prev["degree"])
        parts.append(cur_metric)
        return " ".join(parts), True

    # Case 4: Asking about eligibility/cutoff/admission right after a branch ("fee for cse" -> "how about the eligibility")
    if cur_metric in {"eligibility", "cutoff", "quota"} and cur_degree is None:
        if prev["degree"]:
            return f"{prev['degree']} {cur_metric}", True
        if prev["domain"] == "admissions":
            return f"B.E. {cur_metric}", True
        return cleaned, False

    # Case 5: Pronoun-based reference carrying forward full previous anchor
    if _PRONOUN_RE.search(low):
        anchor_parts = [p for p in (prev["gender"], prev["domain"], prev["degree"]) if p]
        if anchor_parts:
            replaced = _PRONOUN_RE.sub(" ", cleaned)
            replaced = re.sub(r"\s+", " ", replaced).strip(" ?.,")
            return f"{' '.join(anchor_parts)} {replaced}".strip(), True

    return cleaned, False

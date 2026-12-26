"""Kannada & bilingual (English + Kannada) language detection and verified translations for AURA.

Works 100% free and offline in retrieval_only mode without external translation APIs,
and never fabricates college figures (all numbers, codes, emails, and phones match the
verified English knowledge base verbatim).
"""

import re
from typing import Literal

ReplyLang = Literal["en", "kn", "both", "hi"]

_KANNADA_CHAR_RE = re.compile(r"[\u0C80-\u0CFF]")
_HINDI_CHAR_RE = re.compile(r"[\u0900-\u097F]")
# Distinct Romanized Kannada (Kanglish) keywords so "Engineering na shulka yeshtu?" auto-replies in Kannada
_KANGLISH_RE = re.compile(
    r"\b(?:yeshtu|yestu|eshtu|estu|shulka|ellide|ellidhe|yellide|yellidhe|"
    r"pravesha|daakhala|arhate|arhata|granthalaya|pranshupala|vidyarthivetana|"
    r"vilasa|samparka|niyamagalu|mahiti|maahiti|vivaragalu|yaaru|yavudu|yavaga|"
    r"hegidhe|idheya|samaya)\b",
    re.IGNORECASE,
)

_BOTH_REQUEST_RE = re.compile(
    r"\b(?:both|bilingual|kannada\s+(?:and|&|\+)\s+english|english\s+(?:and|&|\+)\s+kannada)\b",
    re.IGNORECASE,
)
_KN_REQUEST_RE = re.compile(
    r"\b(?:in\s+kannada|kannada\s+please|kannada\s+pls|kannadadalli|kannada\s+reply|"
    r"reply\s+in\s+kannada|answer\s+in\s+kannada|explain\s+in\s+kannada|tell\s+in\s+kannada|"
    r"translate\s+to\s+kannada|kanada)\b",
    re.IGNORECASE,
)
_EN_REQUEST_RE = re.compile(
    r"\b(?:in\s+english|english\s+please|english\s+pls|reply\s+in\s+english|"
    r"answer\s+in\s+english|explain\s+in\s+english)\b",
    re.IGNORECASE,
)

# Strip language-request phrases before matching topics so "cse fee in kannada" -> "cse fee"
_LANG_PHRASE_STRIP_RE = re.compile(
    r"\b(?:(?:please|pls|plz)\s+)?(?:(?:reply|answer|explain|tell|give|say|write|translate)\s+)?"
    r"(?:(?:it|this|that|above)\s+)?(?:to|in)\s+"
    r"(?:both\s+)?(?:kannada\s+(?:and|&|\+)\s+english|english\s+(?:and|&|\+)\s+kannada|kannada|kanada|english)"
    r"(?:\s+(?:please|pls|plz))?\b|\bkannadadalli\b|\bbilingual\b",
    re.IGNORECASE,
)


def detect_reply_language(
    raw_question: str,
    requested: str = "auto",
) -> tuple[ReplyLang, str, bool]:
    """Returns (target_lang, cleaned_question_without_lang_phrase, is_pure_lang_switch)."""
    text = raw_question.strip()

    explicit_phrase: ReplyLang | None = None
    if _BOTH_REQUEST_RE.search(text):
        explicit_phrase = "both"
    elif _KN_REQUEST_RE.search(text):
        explicit_phrase = "kn"
    elif _EN_REQUEST_RE.search(text):
        explicit_phrase = "en"

    script_lang: ReplyLang | None = None
    if _KANNADA_CHAR_RE.search(text) or _KANGLISH_RE.search(text):
        script_lang = "kn"
    elif _HINDI_CHAR_RE.search(text):
        script_lang = "hi"

    cleaned = _LANG_PHRASE_STRIP_RE.sub(" ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?.,!:-")
    # If the user only said "in kannada" / "in english" / "both", treat as a repeat/translate request
    is_pure_switch = explicit_phrase is not None and (
        len(re.sub(r"[^a-zA-Z0-9\u0C80-\u0CFF]", "", cleaned)) < 2
        or cleaned.lower() in {"it", "this", "that", "same", "above", "me", "please", "pls"}
    )

    # Explicit typed phrase ("in kannada") wins, then user's Reply toggle (en/kn/both), then script auto-detect
    if explicit_phrase is not None:
        return explicit_phrase, (cleaned if cleaned else text), is_pure_switch
    if requested in {"en", "kn", "both"}:
        return requested, text, False  # type: ignore[return-value]
    if script_lang is not None:
        return script_lang, text, False
    return "en", text, False


KANNADA_FALLBACK = (
    "ಈ ವಿಷಯದ ಬಗ್ಗೆ ಸದ್ಯ ನನ್ನ ಬಳಿ ಖಚಿತ ಮಾಹಿತಿ ಇಲ್ಲ.\n\n"
    "ದಯವಿಟ್ಟು https://aiems.edu.in/ ವೆಬ್‌ಸೈಟ್ ನೋಡಿ ಅಥವಾ ಕಾಲೇಜು ಕಚೇರಿಯನ್ನು ನೇರವಾಗಿ ಸಂಪರ್ಕಿಸಿ:\n"
    "- **ಫೋನ್:** +91 9036568150, +91 9141201831\n"
    "- **ಇಮೇಲ್:** principal@aiems.edu.in"
)

KANNADA_LIVE_UPDATE_PREFIX = "ಇತ್ತೀಚೆಗೆ ನವೀಕರಿಸಲಾದ ಅಧಿಕೃತ ಮಾಹಿತಿ (English):"

# Verified Kannada answers for every core AIEMS topic_id (matching English facts verbatim)
KANNADA_ANSWERS: dict[str, str] = {
    "greeting": (
        "ನಮಸ್ಕಾರ! ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ, ಕೇಳಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದಗಳು. ನಾನು **AURA** — AIEMS ಸಹಾಯಕ.\n\n"
        "ನೀವು B.E., MBA, M.Tech, Diploma ಪ್ರವೇಶ, ಶುಲ್ಕ, KCET/COMEDK ಕಟ್‌ಆಫ್, ಅಧ್ಯಾಪಕರು, "
        "ಪ್ಲೇಸ್‌ಮೆಂಟ್ಸ್, ಹಾಸ್ಟೆಲ್, ಗ್ರಂಥಾಲಯ ಅಥವಾ ಬಸ್ ಮಾರ್ಗಗಳ ಬಗ್ಗೆ ಕೇಳಬಹುದು."
    ),
    "about_aiems": (
        "ಅಮೃತ ಇನ್‌ಸ್ಟಿಟ್ಯೂಟ್ ಆಫ್ ಎಂಜಿನಿಯರಿಂಗ್ ಅಂಡ್ ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್ ಸೈನ್ಸಸ್ (AIEMS) ಬೆಂಗಳೂರಿನ ಬಿಡದಿಯಲ್ಲಿರುವ "
        "ಖಾಸಗಿ, ಸಹ-ಶಿಕ್ಷಣ ಕಾಲೇಜಾಗಿದೆ. ಇದು 2008 ರಲ್ಲಿ ಬಾಗಲಕೋಟೆಯ ಬಿವಿವಿ ಸಂಘ (BVVS) ಅಡಿಯಲ್ಲಿ ಸ್ಥಾಪನೆಯಾಗಿದೆ. "
        "ಇದು VTU ಬೆಳಗಾವಿಗೆ ಸಂಯೋಜಿತವಾಗಿದೆ, AICTE ಮತ್ತು ಕರ್ನಾಟಕ ಸರ್ಕಾರದ ಅನುಮೋದನೆ ಹೊಂದಿದೆ ಮತ್ತು NAAC B++ ಮಾನ್ಯತೆ ಪಡೆದಿದೆ."
    ),
    "bvvs_trust": (
        "AIEMS ಬಾಗಲಕೋಟೆಯ ಬಸವೇಶ್ವರ ವೀರಶೈವ ವಿದ್ಯಾವರ್ಧಕ ಸಂಘ (BVVS) ಅಡಿಯಲ್ಲಿ ನಡೆಯುತ್ತದೆ. "
        "ಈ ಟ್ರಸ್ಟ್ ಎಂಜಿನಿಯರಿಂಗ್, ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್, ವೈದ್ಯಕೀಯ, ಫಾರ್ಮಸಿ, ಕಾನೂನು ಸೇರಿದಂತೆ 160 ಕ್ಕೂ ಹೆಚ್ಚು ಸಂಸ್ಥೆಗಳನ್ನು ನಡೆಸುತ್ತದೆ. "
        "ಅಧ್ಯಕ್ಷ ಡಾ. ವೀರಣ್ಣ ಸಿ. ಚರಂತಿಮಠ ಅವರ ದೃಷ್ಟಿಕೋನ ಮತ್ತು ಬೀಳೂರಿನ ಶ್ರೀ ಗುರುಬಸವ ಸ್ವಾಮೀಜಿಯವರ ಪ್ರೇರಣೆಯಿಂದ ಸ್ಥಾಪನೆಯಾಗಿದೆ."
    ),
    "established_year": "AIEMS 2008 ರಲ್ಲಿ ಬೆಂಗಳೂರಿನಲ್ಲಿ ಸ್ಥಾಪನೆಯಾಯಿತು.",
    "affiliation_approval": (
        "AIEMS ವಿಶ್ವೇಶ್ವರಯ್ಯ ತಾಂತ್ರಿಕ ವಿಶ್ವವಿದ್ಯಾಲಯ (VTU), ಬೆಳಗಾವಿಗೆ ಸಂಯೋಜಿತವಾಗಿದೆ ಮತ್ತು "
        "AICTE (ನವದೆಹಲಿ) ಹಾಗೂ ಕರ್ನಾಟಕ ಸರ್ಕಾರದಿಂದ ಅನುಮೋದನೆ ಪಡೆದಿದೆ."
    ),
    "naac_grade": (
        "AIEMS ಗೆ **NAAC B++** ಮಾನ್ಯತೆ ಲಭಿಸಿದೆ. NAAC ಪ್ರಮಾಣಪತ್ರ, SSR, IIQA, DVV ಮತ್ತು Criterion 1–7 ದಾಖಲೆಗಳನ್ನು "
        "ಅಧಿಕೃತ NAAC ಪುಟದಲ್ಲಿ ವೀಕ್ಷಿಸಬಹುದು."
    ),
    "careers360_rating": "2026 ರಲ್ಲಿ Careers360 ಭಾರತದ ಅತ್ಯುತ್ತಮ ಎಂಜಿನಿಯರಿಂಗ್ ಸಂಸ್ಥೆಗಳಲ್ಲಿ AIEMS ಗೆ **AA+** ರೇಟಿಂಗ್ ನೀಡಿದೆ.",
    "campus_area": "AIEMS ಕ್ಯಾಂಪಸ್ ಬಿಡದಿ, ಬೆಂಗಳೂರಿನ ಹಸಿರು ಪರಿಸರದಲ್ಲಿ ಸುಮಾರು 14.35 ರಿಂದ 14.5 ಎಕರೆ ವಿಸ್ತೀರ್ಣದಲ್ಲಿದೆ.",
    "faculty_student_count": "ಕಾಲೇಜು ಪ್ರೊಫೈಲ್ ಪ್ರಕಾರ AIEMS ನಲ್ಲಿ 8 ವಿಭಾಗಗಳು, 118 ಅಧ್ಯಾಪಕರು ಮತ್ತು ಸುಮಾರು 1,320 ವಿದ್ಯಾರ್ಥಿಗಳಿದ್ದಾರೆ.",
    "vision": (
        "ಮಾನವೀಯ ಮೌಲ್ಯಗಳೊಂದಿಗೆ ವಿಶ್ವದರ್ಜೆಯ ವಿದ್ಯಾರ್ಥಿಗಳನ್ನು ರೂಪಿಸಿ, ಜಾಗತಿಕ ಮಟ್ಟದ ಎಂಜಿನಿಯರಿಂಗ್ ಸಂಸ್ಥೆಯನ್ನು "
        "ನಿರ್ಮಿಸುವುದೇ AIEMS ನ ದೃಷ್ಟಿಕೋನವಾಗಿದೆ."
    ),
    "mission": (
        "AIEMS ನ ಧ್ಯೇಯಗಳು:\n"
        "- ಭವಿಷ್ಯದ ಅಗತ್ಯಗಳಿಗೆ ತಕ್ಕಂತೆ ಎಂಜಿನಿಯರಿಂಗ್ ಶಿಕ್ಷಣವನ್ನು ಮರುರೂಪಿಸುವುದು.\n"
        "- ವಿಶ್ವದರ್ಜೆಯ ಎಂಜಿನಿಯರಿಂಗ್ ಮತ್ತು ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್ ಸಂಸ್ಥೆಯನ್ನು ನಿರ್ಮಿಸುವುದು.\n"
        "- ಶಿಕ್ಷಣ ಮತ್ತು ಸಂಶೋಧನೆಯಲ್ಲಿ ಆಸಕ್ತಿ ಇರುವ ಉತ್ತಮ ಅಧ್ಯಾಪಕರನ್ನು ಆಕರ್ಷಿಸುವುದು.\n"
        "- ವಿದ್ಯಾರ್ಥಿಗಳ ಆಂತರಿಕ ಶಕ್ತಿಯನ್ನು ಹೊರತಂದು ಜವಾಬ್ದಾರಿಯುತ ಜಾಗತಿಕ ನಾಗರಿಕರನ್ನಾಗಿ ರೂಪಿಸುವುದು."
    ),
    "why_choose_aiems": (
        "ವಿದ್ಯಾರ್ಥಿಗಳು AIEMS ಅನ್ನು ಆಯ್ಕೆ ಮಾಡಲು ಪ್ರಮುಖ ಕಾರಣಗಳು:\n"
        "- ಅನುಭವಿ ಅಧ್ಯಾಪಕರು, ಆಧುನಿಕ ಪ್ರಯೋಗಾಲಯಗಳು ಮತ್ತು VTU ಇ-ಕನ್ಸೋರ್ಟಿಯಂ ಸೌಲಭ್ಯವಿರುವ Koha ಗ್ರಂಥಾಲಯ.\n"
        "- CCTV ಕಣ್ಗಾವಲು ಮತ್ತು 500 Mbps ಇಂಟರ್‌ನೆಟ್‌ನೊಂದಿಗೆ 24x7 Wi-Fi ಕ್ಯಾಂಪಸ್.\n"
        "- VTU ಮಾನ್ಯತೆ ಪಡೆದ ಸಂಶೋಧನಾ ಕೇಂದ್ರ (Amruta-Samshodhana) ಮತ್ತು AIEMS-Toyota Centre of Excellence.\n"
        "- ಬಲಿಷ್ಠ ಕೈಗಾರಿಕಾ MoU ಗಳು ಮತ್ತು 82%+ ಪ್ಲೇಸ್‌ಮೆಂಟ್ ದಾಖಲೆ.\n"
        "- ಪ್ರತ್ಯೇಕ ಹುಡುಗರ ಮತ್ತು ಹುಡುಗಿಯರ ಹಾಸ್ಟೆಲ್, ಕ್ಯಾಂಟೀನ್, ಬೆಂಗಳೂರು ಬಸ್ ಸೇವೆ ಮತ್ತು ಬಿಡದಿಯಿಂದ ಉಚಿತ ಶಟಲ್."
    ),
    "all_courses": (
        "AIEMS ನಲ್ಲಿ ಲಭ್ಯವಿರುವ ಕೋರ್ಸ್‌ಗಳು:\n"
        "- **B.E. (4 ವರ್ಷ):** CSE, AI & ML, ISE, ECE, Mechanical, ಮತ್ತು Civil Engineering.\n"
        "- **PG (2 ವರ್ಷ):** MBA (Marketing, HR, Finance, Business Analytics), M.Tech in CSE (AI & ML), ಮತ್ತು M.Tech in VLSI Design & Embedded Systems.\n"
        "- **Diploma / Polytechnic (3 ವರ್ಷ):** Civil, CSE, ECE, ಮತ್ತು Mechanical.\n"
        "- **ಸಂಶೋಧನೆ:** Ph.D ಮತ್ತು M.Sc by Research (Computer Science, Civil, ECE, Physics)."
    ),
    "be_details": (
        "**4 ವರ್ಷದ B.E. ಕೋರ್ಸ್‌ಗಳು (VTU · AICTE)**\n"
        "KCET ಕೋಡ್: **E168**  ·  COMEDK ಕೋಡ್: **E203**\n\n"
        "- **CSE:** 120 ಸೀಟುಗಳು\n"
        "- **AI & ML:** 120 ಸೀಟುಗಳು\n"
        "- **ECE:** 60 ಸೀಟುಗಳು\n"
        "- **ISE:** 60 ಸೀಟುಗಳು\n"
        "- **Mechanical:** 30 ಸೀಟುಗಳು\n"
        "- **Civil:** 30 ಸೀಟುಗಳು\n\n"
        "**ಶುಲ್ಕ ಮತ್ತು ಪ್ರವೇಶ**\n"
        "- ಕಾಲೇಜು ಶುಲ್ಕ: **Rs 1,21,610**\n"
        "- ಸೀಟುಗಳು: KCET (45%), COMEDK (30%), Management (25%)"
    ),
    "cse_details": (
        "Computer Science & Engineering (CSE) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **120 ಸೀಟುಗಳು** ಇವೆ "
        "(3 ವರ್ಷದ ಡಿಪ್ಲೊಮಾದಲ್ಲಿ 60 ಸೀಟುಗಳು). ತಿಳಿಸಲಾದ B.E. ಕಾಲೇಜು ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "aiml_details": (
        "Artificial Intelligence & Machine Learning (AIML) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **120 ಸೀಟುಗಳು** ಇವೆ. "
        "M.Tech in CSE (AI & ML) ನಲ್ಲಿ 18 ಸೀಟುಗಳಿವೆ. ತಿಳಿಸಲಾದ B.E. ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "ise_details": (
        "Information Science & Engineering (ISE) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **60 ಸೀಟುಗಳು** ಇವೆ. "
        "ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು: ಡಾ. ಬಿ.ಐ.ಡಿ. ಕುಮಾರ್. ತಿಳಿಸಲಾದ B.E. ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "ece_details": (
        "Electronics & Communication Engineering (ECE) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **60 ಸೀಟುಗಳು** ಇವೆ "
        "(ಡಿಪ್ಲೊಮಾದಲ್ಲಿ 60 ಸೀಟುಗಳು). ತಿಳಿಸಲಾದ B.E. ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "mech_details": (
        "Mechanical Engineering (ME) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **30 ಸೀಟುಗಳು** ಇವೆ "
        "(ಡಿಪ್ಲೊಮಾದಲ್ಲಿ 60 ಸೀಟುಗಳು). HOD: ಡಾ. ರಾಜೇಶ್ವರ್ ಕಡದೇವರಮಠ. ತಿಳಿಸಲಾದ B.E. ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "civil_details": (
        "Civil Engineering (CE) 4 ವರ್ಷದ B.E. ಕೋರ್ಸ್ ಆಗಿದ್ದು **30 ಸೀಟುಗಳು** ಇವೆ "
        "(ಡಿಪ್ಲೊಮಾದಲ್ಲಿ 60 ಸೀಟುಗಳು). HOD: ಡಾ. ಅಕ್ಷತಾ ಆನಂದ್ ಮುಲಗುಂದ. ತಿಳಿಸಲಾದ B.E. ಶುಲ್ಕ: **Rs 1,21,610**."
    ),
    "mba_details": (
        "AIEMS ನಲ್ಲಿ 2 ವರ್ಷದ VTU-ಸಂಯೋಜಿತ MBA ಕೋರ್ಸ್ (60 ಸೀಟುಗಳು, PGCET ಕೋಡ್: **B117**, 50% PGCET / 50% Management).\n"
        "ವಿಭಾಗಗಳು: Marketing, HR, Financial Management, ಮತ್ತು Business Analytics. ತಿಳಿಸಲಾದ ಶುಲ್ಕ: **Rs 68,560**."
    ),
    "pg_details": (
        "AIEMS ನಲ್ಲಿ 3 ಸ್ನಾತಕೋತ್ತರ (PG) ಕೋರ್ಸ್‌ಗಳಿವೆ (PGCET ಕೋಡ್ **B117**):\n"
        "- MBA (2 ವರ್ಷ, 60 ಸೀಟುಗಳು) — ಶುಲ್ಕ: Rs 68,560.\n"
        "- M.Tech in CSE (AI & ML) — 18 ಸೀಟುಗಳು.\n"
        "- M.Tech in VLSI Design & Embedded Systems — 18 ಸೀಟುಗಳು."
    ),
    "mtech_details": (
        "AIEMS ನಲ್ಲಿ ಎರಡು M.Tech ಕೋರ್ಸ್‌ಗಳಿವೆ (PGCET ಕೋಡ್ **B117**, 50% PGCET ಕೋಟಾ):\n"
        "- M.Tech in CSE (AI & ML) — 18 ಸೀಟುಗಳು\n"
        "- M.Tech in VLSI Design & Embedded Systems — 18 ಸೀಟುಗಳು"
    ),
    "diploma_details": (
        "AIEMS Polytechnic ನಲ್ಲಿ AICTE ಮತ್ತು DTE ಕರ್ನಾಟಕ ಅನುಮೋದಿತ 3 ವರ್ಷದ ಡಿಪ್ಲೊಮಾ ಕೋರ್ಸ್‌ಗಳಿವೆ "
        "(ಪ್ರತಿಯೊಂದಕ್ಕೂ 60 ಸೀಟುಗಳು): Civil, CSE, ECE, ಮತ್ತು Mechanical.\n"
        "ಸಂಪರ್ಕ: ಪ್ರೊ. ಕರಿ ರಾಮಕೃಷ್ಣ, +91 9141201834, aiemspolytechnic@gmail.com."
    ),
    "phd_research": (
        "AIEMS ನ VTU-ಅನುಮೋದಿತ ಸಂಶೋಧನಾ ಕೇಂದ್ರ **Amruta-Samshodhana** ನಲ್ಲಿ Computer Science, Civil, ECE "
        "ಮತ್ತು Physics ವಿಷಯಗಳಲ್ಲಿ Ph.D ಮತ್ತು M.Sc by Research ಲಭ್ಯವಿದೆ (ಪೂರ್ಣಾವಧಿ 3 ವರ್ಷ / ಅರೆಕಾಲಿಕ 6 ವರ್ಷ)."
    ),
    "lateral_entry": (
        "ಡಿಪ್ಲೊಮಾ ಪೂರ್ಣಗೊಳಿಸಿದವರು **Lateral Entry (DCET)** ಮೂಲಕ ನೇರವಾಗಿ B.E. 2ನೇ ವರ್ಷಕ್ಕೆ ಸೇರಬಹುದು "
        "(ಪ್ರತಿ ಶಾಖೆಯಲ್ಲಿ ಸುಮಾರು 10% ಹೆಚ್ಚುವರಿ ಸೀಟುಗಳು). ಖಚಿತ ಸೀಟುಗಳಿಗೆ +91 9036568150 / +91 9141201831 ಸಂಪರ್ಕಿಸಿ."
    ),
    "be_fee": (
        "ವೆಬ್‌ಸೈಟ್ ಪ್ರಕಾರ B.E. ಕಾಲೇಜು ಶುಲ್ಕ **Rs 1,21,610** (ಪ್ರವೇಶ ಮಾರ್ಗದ ಪ್ರಕಾರ ಸರ್ಕಾರಿ ನಿಯಮಗಳು ಅನ್ವಯಿಸುತ್ತವೆ). "
        "ವರ್ಗವಾರು ಅಥವಾ ಶಾಖಾವಾರು ಖಚಿತ ಶುಲ್ಕಕ್ಕಾಗಿ ಪ್ರವೇಶ ಕಚೇರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ: +91 9036568150 / +91 9141201831."
    ),
    "mba_fee": (
        "ವೆಬ್‌ಸೈಟ್ ಪ್ರಕಾರ MBA ಕಾಲೇಜು ಶುಲ್ಕ **Rs 68,560**. ಪ್ರಸ್ತುತ ವರ್ಷದ ಖಚಿತ ಶುಲ್ಕಕ್ಕಾಗಿ "
        "+91 9036568150 / +91 9141201831 ಗೆ ಕರೆ ಮಾಡಿ."
    ),
    "diploma_mtech_fee": (
        "Diploma / Polytechnic ಅಥವಾ M.Tech ನ ಖಚಿತ ಶುಲ್ಕ ಇಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ. "
        "ದಯವಿಟ್ಟು ನೇರವಾಗಿ +91 9036568150 / +91 9141201831 (ಪಾಲಿಟೆಕ್ನಿಕ್‌ಗಾಗಿ +91 9141201834) ಗೆ ಸಂಪರ್ಕಿಸಿ."
    ),
    "entrance_codes": (
        "AIEMS ನ ಅಧಿಕೃತ ಪ್ರವೇಶ ಪರೀಕ್ಷಾ ಕೋಡ್‌ಗಳು:\n"
        "- KCET (B.E.): **E168**\n"
        "- COMEDK (B.E.): **E203**\n"
        "- PGCET (MBA / PG): **B117**"
    ),
    "admissions_process": (
        "2026-27 ಅರ್ಜಿಗಳು https://aiems.in8.nopaperforms.com/ ನಲ್ಲಿ ತೆರೆದಿವೆ.\n"
        "- B.E. ಸೀಟುಗಳು: KCET (45%), COMEDK (30%), Management (25%).\n"
        "- MBA ಸೀಟುಗಳು: KCET / PGCET (50%), Management (50%) — PGCET ಮತ್ತು KMAT ಮಾನ್ಯ.\n"
        "ಸಂಪರ್ಕ: B.E./MBA (+91 9036568150 / +91 9141201831), Diploma (+91 9141201834)."
    ),
    "scholarships": (
        "AIEMS ನಲ್ಲಿ ಲಭ್ಯವಿರುವ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು:\n"
        "- ಕರ್ನಾಟಕ ರಾಜ್ಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪೋರ್ಟಲ್ (SSP) — SC, ST, OBC ವಿದ್ಯಾರ್ಥಿಗಳಿಗೆ (ಸಾಮಾನ್ಯವಾಗಿ ಫೆಬ್ರವರಿ–ಜೂನ್).\n"
        "- ರಾಷ್ಟ್ರೀಯ ವಿದ್ಯಾರ್ಥಿವೇತನ ಪೋರ್ಟಲ್ (NSP): https://scholarships.gov.in/\n"
        "- ಕಾಲೇಜಿನ ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್ ಮತ್ತು ಮೆರಿಟ್ ವಿದ್ಯಾರ್ಥಿವೇತನಗಳು."
    ),
    "be_eligibility": (
        "B.E. ಪ್ರವೇಶ ಅರ್ಹತೆ:\n"
        "- ಇಂಗ್ಲಿಷ್‌ನೊಂದಿಗೆ 2nd PUC / 12ನೇ ತರಗತಿ ಉತ್ತೀರ್ಣರಾಗಿರಬೇಕು.\n"
        "- ಭೌತಶಾಸ್ತ್ರ ಮತ್ತು ಗಣಿತ ಕಡ್ಡಾಯ + ರಸಾಯನಶಾಸ್ತ್ರ / ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್ / ಎಲೆಕ್ಟ್ರಾನಿಕ್ಸ್ / ಬಯೋ-ಟೆಕ್ / ಜೀವಶಾಸ್ತ್ರ ಇವುಗಳಲ್ಲಿ ಒಂದು.\n"
        "- ಸಾಮಾನ್ಯ ವರ್ಗಕ್ಕೆ ಕನಿಷ್ಠ **45%** (ಕರ್ನಾಟಕ SC/ST/OBC ಗೆ **40%**).\n"
        "- ಪ್ರವೇಶ: KCET (E168), COMEDK (E203), ಅಥವಾ Management ಕೋಟಾ."
    ),
    "mba_eligibility": (
        "MBA ಪ್ರವೇಶಕ್ಕೆ ಮಾನ್ಯತೆ ಪಡೆದ ಯಾವುದೇ ಪದವಿಯಲ್ಲಿ (10+2+3 ಅಥವಾ 10+2+4) ಕನಿಷ್ಠ **50%** ಅಂಕಗಳು "
        "(ಮೀಸಲು ವರ್ಗಕ್ಕೆ **45%**) ಬೇಕು. PGCET (B117), KMAT, CMAT ಅಥವಾ Management ಕೋಟಾ ಮೂಲಕ ಸೇರಬಹುದು."
    ),
    "mtech_eligibility": (
        "M.Tech ಪ್ರವೇಶಕ್ಕೆ ಸಂಬಂಧಿತ B.E./B.Tech ಪದವಿಯೊಂದಿಗೆ VTU ಮತ್ತು AICTE ನಿಯಮಿತ ಕನಿಷ್ಠ ಅಂಕಗಳು ಬೇಕು. "
        "ಪ್ರವೇಶ: Karnataka PGCET ಅಥವಾ GATE."
    ),
    "diploma_eligibility": (
        "3 ವರ್ಷದ ಡಿಪ್ಲೊಮಾ / ಪಾಲಿಟೆಕ್ನಿಕ್ ಕೋರ್ಸ್‌ಗಳಿಗೆ **SSLC / 10ನೇ ತರಗತಿ** ಉತ್ತೀರ್ಣರಾಗಿರಬೇಕು. "
        "ಮಾಹಿತಿಗೆ +91 9141201834 ಗೆ ಕರೆ ಮಾಡಿ."
    ),
    "lateral_eligibility": (
        "B.E. Lateral Entry (ನೇರವಾಗಿ 2ನೇ ವರ್ಷ) ಗೆ 3 ವರ್ಷದ ಎಂಜಿನಿಯರಿಂಗ್ ಡಿಪ್ಲೊಮಾ ಅಥವಾ ಗಣಿತದೊಂದಿಗೆ B.Sc. ಪದವಿ ಬೇಕು. "
        "DCET ಅಥವಾ ಮ್ಯಾನೇಜ್‌ಮೆಂಟ್ ಕೋಟಾ ಮೂಲಕ ಪ್ರವೇಶ."
    ),
    "cse_cutoff": (
        "AIEMS CSE (General Merit - GM) ಪ್ರಕಟಿತ ಕಟ್-ಆಫ್ ರಾಂಕ್‌ಗಳು (KEA/COMEDK ಟ್ರ್ಯಾಕರ್‌ಗಳಿಂದ — ಅಧಿಕೃತ ಪಟ್ಟಿಗಾಗಿ cetonline.karnataka.gov.in ನೋಡಿ):\n"
        "- **KCET 2025 (E168):** ~71,980 (R1) | ~1,03,159 (R2) | **~2,28,555 (ಅಂತಿಮ / R3)**.\n"
        "- **KCET 2026 (R2 ವರೆಗೆ ತಾತ್ಕಾಲಿಕ):** ~1,46,117.\n"
        "- **COMEDK (E203):** ~1,10,891 (2025 ಅಂತಿಮ) | ~88,961–1,00,080 (2024).\n"
        "ನಿಮ್ಮ ರಾಂಕ್ ಸುಮಾರು 2,00,000 ಇದ್ದರೆ, 2025 ರ ಅಂತಿಮ ಸುತ್ತಿನಲ್ಲಿ CSE ಲಭ್ಯವಿತ್ತು; AI & ML, ISE, ECE, Mechanical, Civil, ವಿಸ್ತೃತ ಸುತ್ತು, COMEDK ಅಥವಾ Management ಕೋಟಾ ಸಹ ಉತ್ತಮ ಆಯ್ಕೆಗಳಾಗಿವೆ."
    ),
    "kcet_cutoff_all": (
        "AIEMS KCET GM ಕಟ್-ಆಫ್ ರಾಂಕ್‌ಗಳು (ಕೋಡ್ **E168**, Shiksha/KeyExamDates/EdCore ಪ್ರಕಾರ):\n"
        "- **KCET 2025:** CSE ~2,28,555 | AI & ML ~2,60,927 | ISE ~2,13,400 | ECE ~2,41,429 | Mechanical ~1,44,054 (R1) | Civil ~1,41,360 (R1).\n"
        "- **KCET 2026 (ತಾತ್ಕಾಲಿಕ R2):** AI & ML ~1,29,645 | CSE ~1,46,117 | ECE ~1,81,665 | Mechanical ~2,58,028 | Civil ~2,73,184.\n"
        "ಮೀಸಲು ವರ್ಗಗಳ (2A, 2B, 3A, 3B, SC, ST) ರಾಂಕ್‌ಗಳು ಸುತ್ತಿನ ಪ್ರಕಾರ ಬದಲಾಗುತ್ತವೆ — cetonline.karnataka.gov.in ನೋಡಿ."
    ),
    "comedk_cutoff": (
        "AIEMS COMEDK 2025 GM ಅಂತಿಮ ರಾಂಕ್‌ಗಳು (ಕೋಡ್ **E203**):\n"
        "- CSE: ~1,10,891 | ECE: ~1,03,927 | Mechanical: ~87,491 | AI & ML: ~81,494 | Civil: ~81,346 | ISE: ~74,414.\n"
        "ಅಧಿಕೃತ PDF ಗಳಿಗಾಗಿ https://www.comedk.org/ ನೋಡಿ."
    ),
    "pgcet_mba_cutoff": (
        "AIEMS MBA (PGCET ಕೋಡ್ **B117**) ಪ್ರಕಟಿತ GM ಕಟ್-ಆಫ್ ರಾಂಕ್: 2024 ರಲ್ಲಿ ~22,449 ಮತ್ತು 2025 Round 1 ರಲ್ಲಿ ~27,471. "
        "ಮೀಸಲು ವರ್ಗಗಳ ರಾಂಕ್‌ಗಳು ಸಾಮಾನ್ಯವಾಗಿ ಸುಮಾರು 24,300 ರಿಂದ 31,800+ ವರೆಗೆ ಇದ್ದವು."
    ),
    "rank_2_lakh_options": (
        "ನಿಮ್ಮ KCET ರಾಂಕ್ ಸುಮಾರು **2,00,000** ಇದ್ದರೆ (ಕೋಡ್ **E168**, GM):\n"
        "- **2025 ಅಂತಿಮ ಸುತ್ತು:** CSE (~2,28,555), AI & ML (~2,60,927), ISE (~2,13,400), ECE (~2,41,429) ಇವೆಲ್ಲವೂ 2,00,000 ದಾಟಿ ಲಭ್ಯವಿದ್ದವು.\n"
        "- **2026 ತಾತ್ಕಾಲಿಕ R2:** Mechanical (~2,58,028) ಮತ್ತು Civil (~2,73,184) 2,00,000 ದಾಟಿವೆ.\n"
        "ಇತರ ಆಯ್ಕೆಗಳು: Round 2 / Extended Round (R3) ಗೆ ಕಾಯಿರಿ, AI & ML/ISE/ECE/Mech/Civil ಆಯ್ಕೆ ಮಾಡಿ, COMEDK (**E203**) ಅಥವಾ Management ಕೋಟಾ (+91 9036568150 / +91 9141201831) ಪ್ರಯತ್ನಿಸಿ."
    ),
    "hostel_overview": (
        "ಹೌದು, AIEMS ನಲ್ಲಿ 24/7 ಭದ್ರತೆಯೊಂದಿಗೆ ಹುಡುಗರು ಮತ್ತು ಹುಡುಗಿಯರಿಗೆ ಪ್ರತ್ಯೇಕ ಹಾಸ್ಟೆಲ್‌ಗಳಿವೆ:\n"
        "- ಸಾಮರ್ಥ್ಯ: ಹುಡುಗಿಯರು ~93, ಹುಡುಗರು ~110.\n"
        "- ಕೊಠಡಿಗಳು: ಅಟ್ಯಾಚ್ಡ್ ಬಾತ್‌ರೂಮ್ ಮತ್ತು ಲಿಫ್ಟ್ ಸೌಲಭ್ಯದೊಂದಿಗೆ 3-ಶೇರಿಂಗ್ / 5-ಶೇರಿಂಗ್.\n"
        "- ಸೌಲಭ್ಯಗಳು: ಬೆಡ್, ಸ್ಟಡಿ ಟೇಬಲ್, ವಾರ್ಡ್‌ರೋಬ್, ಸ್ಟಡಿ ಏರಿಯಾ, ಒಳಾಂಗಣ ಆಟದ ಸ್ಥಳ."
    ),
    "girls_hostel_rules": (
        "ಹುಡುಗಿಯರ ಹಾಸ್ಟೆಲ್ ಮುಖ್ಯ ನಿಯಮಗಳು:\n"
        "- ಮುಖ್ಯ ಗೇಟ್ ಬೆಳಿಗ್ಗೆ 6:30 ರಿಂದ ಸಂಜೆ 7:00 ರವರೆಗೆ ತೆರೆದಿರುತ್ತದೆ; 7:00 ರೊಳಗೆ ಒಳಗಿರಬೇಕು.\n"
        "- ರಾತ್ರಿ ಹಾಜರಾತಿ 9:30 pm; 7:00 pm ನಂತರ ಲೈಬ್ರರಿ/ಲ್ಯಾಬ್ ಓದಲು ಲಿಖಿತ ಅನುಮತಿ ಬೇಕು.\n"
        "- 7:00 pm ನಂತರ ಹೊರಗಿನವರು ಮತ್ತು ಪುರುಷ ಸಂದರ್ಶಕರಿಗೆ ಪ್ರವೇಶವಿಲ್ಲ."
    ),
    "boys_hostel_rules": (
        "ಹುಡುಗರ ಹಾಸ್ಟೆಲ್ ಮುಖ್ಯ ನಿಯಮಗಳು:\n"
        "- ರಾತ್ರಿ 8:30 pm ಒಳಗೆ ಹಾಸ್ಟೆಲ್‌ಗೆ ಬರಬೇಕು; 9:30 pm ನಲ್ಲಿ ರಾತ್ರಿ ರಿಜಿಸ್ಟರ್ ಸಹಿ.\n"
        "- ಅಂತಿಮ ಪರೀಕ್ಷಾ ಸಮಯದಲ್ಲೂ ಗೇಟ್ 8:30 pm ಕ್ಕೆ ಮುಚ್ಚುತ್ತದೆ."
    ),
    "hostel_dos_donts": (
        "ಹಾಸ್ಟೆಲ್ ನಿಯಮಗಳು: ರಾಗಿಂಗ್ ಸಂಪೂರ್ಣ ನಿಷೇಧ, ಕೊಠಡಿಯಲ್ಲಿ ಅಡುಗೆ/ಎಲೆಕ್ಟ್ರಿಕಲ್ ಹೀಟರ್ ಬಳಕೆಗೆ ಅವಕಾಶವಿಲ್ಲ, "
        "ವಾರ್ಡನ್ ಅನುಮತಿ ಇಲ್ಲದೆ ರಾತ್ರಿ ಹೊರಗೆ ಉಳಿಯಬಾರದು, ಶಿಸ್ತು ಮತ್ತು ಸ್ವಚ್ಛತೆ ಕಾಪಾಡಬೇಕು."
    ),
    "other_facilities": (
        "AIEMS ನ ಇತರ ಸೌಲಭ್ಯಗಳು: 500 Mbps Wi-Fi ಕ್ಯಾಂಪಸ್, CCTV, ಆಧುನಿಕ ಪ್ರಯೋಗಾಲಯಗಳು, ಹೈಜೀನಿಕ್ ಕ್ಯಾಂಟೀನ್, "
        "ಕ್ರೀಡಾ ಸೌಲಭ್ಯಗಳು, AIEMS-Toyota Centre of Excellence, ಮತ್ತು ಬಸ್ ಸೇವೆ."
    ),
    "library_timings": "AIEMS ಕೇಂದ್ರ ಗ್ರಂಥಾಲಯದ ಸಮಯ: ಸೋಮವಾರ–ಶನಿವಾರ ಬೆಳಿಗ್ಗೆ **9:00 am ರಿಂದ ಸಂಜೆ 7:00 pm** (ಸಾಮಾನ್ಯವಾಗಿ ರಜಾದಿನಗಳಲ್ಲಿ ಮುಚ್ಚಿರುತ್ತದೆ — ದೃಢಪಡಿಸಿ).",
    "librarian": "AIEMS ಗ್ರಂಥಪಾಲಕರನ್ನು +91 9986676800, +91 7676922581 ಅಥವಾ librarian@aiems.edu.in ಮೂಲಕ ಸಂಪರ್ಕಿಸಬಹುದು.",
    "library_details": (
        "AIEMS ಗ್ರಂಥಾಲಯವು Koha/OPAC ತಂತ್ರಜ್ಞಾನದಿಂದ ಆಟೋಮೇಟ್ ಆಗಿದೆ, VTU ಇ-ಕನ್ಸೋರ್ಟಿಯಂ, NDLI, NPTEL, ಇ-ಬುಕ್ಸ್ ಮತ್ತು ಇ-ಜರ್ನಲ್‌ಗಳನ್ನು ಒಳಗೊಂಡಿದೆ. "
        "ಸಮಯ: ಬೆಳಿಗ್ಗೆ 9:00 am ರಿಂದ ಸಂಜೆ 7:00 pm. ಸಂಪರ್ಕ: librarian@aiems.edu.in."
    ),
    "transportation": (
        "AIEMS ಸುಮಾರು 50 km ವ್ಯಾಪ್ತಿಯಲ್ಲಿ **8 ಬಸ್ ಮಾರ್ಗಗಳನ್ನು** ನಡೆಸುತ್ತದೆ (ರಾಮನಗರ, ಚನ್ನಪಟ್ಣ, ಜೆಪಿ ನಗರ, ಜಯನಗರ, "
        "ಕನಕಪುರ, ಜಾಲಹಳ್ಳಿ, ಸುಂಕದಕಟ್ಟೆ, ಬನಶಂಕರಿ, ವಿಜಯನಗರ, ಬಸವೇಶ್ವರನಗರ, ರಾಜಾಜಿನಗರ, ಕೆಂಗೇರಿ, ಆರ್.ಆರ್. ನಗರ). "
        "ಬಿಡದಿ ಕ್ರಾಸ್‌ನಿಂದ ಕಾಲೇಜಿಗೆ **ಉಚಿತ ಶಟಲ್** ಸೇವೆ ಇದೆ."
    ),
    "placements_overview": (
        "**ಪ್ಲೇಸ್‌ಮೆಂಟ್‌ಗಳ ಮುಖ್ಯಾಂಶಗಳು**\n"
        "- **ಪ್ಲೇಸ್‌ಮೆಂಟ್ ದರ:** 82% ಕ್ಕೂ ಹೆಚ್ಚು\n"
        "- **ಕೈಗಾರಿಕಾ ಒಪ್ಪಂದಗಳು:** 27+ MoU ಗಳು *(BITES, BIA, AICTE Internshala, VTU CPC)*\n"
        "- **ತರಬೇತಿ ಮತ್ತು ಪ್ಲೇಸ್‌ಮೆಂಟ್:** ಪ್ರೊ. ಜಾನ್ ಬ್ರೂನೋ *(aiemstpo@gmail.com)*\n\n"
        "**ಪ್ಯಾಕೇಜ್ ವ್ಯಾಪ್ತಿ**\n"
        "- **ಸಾಮಾನ್ಯ ಆಫರ್‌ಗಳು:** Rs 2.4 – 4.0 LPA\n"
        "- **ಅತ್ಯುನ್ನತ MBA ಆಫರ್:** Rs 13.36 LPA *(Jaro Education)*\n"
        "- **B.E. CSE ಹೈಲೈಟ್:** Rs 7.30 – 7.50 LPA *(TCS, Manhattan Associates)*"
    ),
    "placement_director": "ತರಬೇತಿ ಮತ್ತು ಪ್ಲೇಸ್‌ಮೆಂಟ್ ನಿರ್ದೇಶಕರು: **ಪ್ರೊ. ಜಾನ್ ಬ್ರೂನೋ** | ಇಮೇಲ್: aiemstpo@gmail.com.",
    "placement_packages": (
        "**ವರದಿಯಾದ ಪ್ಲೇಸ್‌ಮೆಂಟ್ ಪ್ಯಾಕೇಜ್‌ಗಳು**\n\n"
        "- **ಸಾಮಾನ್ಯ ಆಫರ್‌ಗಳು:** Rs 2.4 – 4.0 LPA\n"
        "- **MBA ಆಫರ್‌ಗಳು:** Rs 4 – 6 LPA *(Pursuit Future Technologies)*\n"
        "- **ಅತ್ಯುನ್ನತ MBA ಆಫರ್:** Rs 13.36 LPA *(Jaro Education)*\n\n"
        "**B.E. CSE ಹೈಲೈಟ್ ಆಫರ್‌ಗಳು**\n"
        "- **Manhattan Associates:** Rs 7.50 LPA\n"
        "- **TCS:** Rs 7.30 LPA"
    ),
    "recruiters": (
        "**ಪ್ರಮುಖ ಕಂಪನಿಗಳು (2025 ಡ್ರೈವ್ಸ್)**\n"
        "- **IT & Tech:** TCS, Infosys, Accenture, Capgemini, Cognizant, Zoho\n"
        "- **Core & Others:** BEL, TVS Electronics, Vodafone Services, IndiaMART, Lenskart, Asian Paints\n\n"
        "**ಹಿಂದಿನ ಪ್ರಮುಖ ಕಂಪನಿಗಳು (2022–2024)**\n"
        "- Wipro, HCL, IBM, Tech Mahindra, Virtusa, Genpact, L&T, Akamai"
    ),
    "skill_programmes": (
        "**ಕೌಶಲ್ಯ ಮತ್ತು ತರಬೇತಿ ಕಾರ್ಯಕ್ರಮಗಳು**\n\n"
        "- **ತಾಂತ್ರಿಕ ಮತ್ತು ಆಪ್ಟಿಟ್ಯೂಡ್:** Path2Math, Zero to Java, Seventh Sense ಆಪ್ಟಿಟ್ಯೂಡ್\n"
        "- **ಭಾಷೆ ಮತ್ತು ಸಂವಹನ:** ACE – Essentials of English *(B.E. ಮತ್ತು MBA)*\n"
        "- **ಸ್ಪರ್ಧಾತ್ಮಕ ಪರೀಕ್ಷೆಗಳು:** GATE, UPSC/KPSC, AFCAT/CDS ಸೆಮಿನಾರ್‌ಗಳು\n"
        "- **ತರಬೇತಿ ಪಾಲುದಾರರು:** Q Spiders, ATAS, Yuvamytr EdTech, EGC LLP"
    ),
    "principal": (
        "**B.E. & MBA ಪ್ರಾಂಶುಪಾಲರು**\n"
        "- **ಹೆಸರು:** ಡಾ. ಸಂತೋಷ್ ಎಂ. ಮುರನಾಳ\n"
        "- **ಫೋನ್:** +91 9036568150, +91 9141201831\n"
        "- **ಇಮೇಲ್:** principal@aiems.edu.in\n\n"
        "**ಪಾಲಿಟೆಕ್ನಿಕ್ (ಡಿಪ್ಲೊಮಾ) ಪ್ರಾಂಶುಪಾಲರು**\n"
        "- **ಹೆಸರು:** ಪ್ರೊ. ಕರಿ ರಾಮಕೃಷ್ಣ\n"
        "- **ಫೋನ್:** +91 9141201834\n"
        "- **ಇಮೇಲ್:** aiemspolytechnic@gmail.com"
    ),
    "dean_academics": (
        "**ಡೀನ್ ಆಫ್ ಅಕಾಡೆಮಿಕ್ಸ್ (Dean of Academics)**\n\n"
        "- **ಡಾ. ರಾಜೇಶ್ವರ್ ಎಸ್. ಕಡದೇವರಮಠ** — ಡೀನ್ ಆಫ್ ಅಕಾಡೆಮಿಕ್ಸ್ & HOD, Mechanical Engineering *(M.E, Ph.D)*\n"
        "- **ಇಮೇಲ್:** dean@aiems.edu.in\n"
        "- **ವಿಭಾಗದ ಇಮೇಲ್:** hodme@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "cse_hod": (
        "**CSE ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ಮಹಂತೇಶ್ ಮಠಪತಿ *(Professor & HOD)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** B.E, M.Tech, Ph.D\n"
        "- **ಇಮೇಲ್:** hodcse@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "cse_assistant_professors": (
        "**CSE ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (13)**\n\n"
        "- **Mr. Srinivasa R** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Anil Kumar K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Kavya B K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Manjunatha T N** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Saravana M K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Jayashree** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Shruthi M H** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Binly Das** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Sumantra Dutta** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Priyanka** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Nayan Das** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Nirmitha S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Nayana R** — Assistant Professor *(B.E, M.Tech)*"
    ),
    "cse_professors": (
        "**CSE ವಿಭಾಗ — ಪ್ರಾಧ್ಯಾಪಕರು (3)**\n\n"
        "- **Dr. Mahantesh Mathapati** — Professor & HOD *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Sridhara S B** — Professor *(B.E, M.Tech, Ph.D, MISTE)*\n"
        "- **Dr. Chhaya S Dule** — Professor *(B.E, M.Tech, Ph.D, PDF)*"
    ),
    "cse_non_teaching": (
        "**CSE ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (7)**\n\n"
        "- **Mr. Krishnamurthi** — Instructor *(B.Sc, 15 yrs)*\n"
        "- **Mrs. Deepthi C S** — Instructor *(Diploma, 1 yr)*\n"
        "- **Ms. Aishwarya** — Instructor\n"
        "- **Ms. Shilpa M** — Lab Instructor *(B.E)*\n"
        "- **Ms. Haripriya** — Programmer *(B.E)*\n"
        "- **Mr. Kushal N** — System Analyst *(Diploma)*\n"
        "- **Mr. Sridhar** — Attender *(PUC)*"
    ),
    "cse_faculty": (
        "**CSE ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (16)**\n"
        "- **Dr. Mahantesh Mathapati** — Professor & HOD *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Sridhara S B** — Professor *(B.E, M.Tech, Ph.D, MISTE)*\n"
        "- **Dr. Chhaya S Dule** — Professor *(B.E, M.Tech, Ph.D, PDF)*\n"
        "- **Mr. Srinivasa R** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Anil Kumar K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Kavya B K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Manjunatha T N** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Saravana M K** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Jayashree** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mrs. Shruthi M H** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Binly Das** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Sumantra Dutta** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Priyanka** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Nayan Das** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Nirmitha S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Nayana R** — Assistant Professor *(B.E, M.Tech)*\n\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (7)**\n"
        "- **Mr. Krishnamurthi** — Instructor *(B.Sc, 15 yrs)*\n"
        "- **Mrs. Deepthi C S** — Instructor *(Diploma, 1 yr)*\n"
        "- **Ms. Aishwarya** — Instructor\n"
        "- **Ms. Shilpa M** — Lab Instructor *(B.E)*\n"
        "- **Ms. Haripriya** — Programmer *(B.E)*\n"
        "- **Mr. Kushal N** — System Analyst *(Diploma)*\n"
        "- **Mr. Sridhar** — Attender *(PUC)*\n\n"
        "**ಇಮೇಲ್:** hodcse@aiems.edu.in"
    ),
    "aiml_hod": (
        "**AIML ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಪ್ರೊ. ಶ್ರೇಯಸ್ ಶಿವನಂಜಪ್ಪ *(Head)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** B.E., M.Tech., M.E.M., (Ph.D)\n"
        "- **ಇಮೇಲ್:** hodaiml@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "aiml_assistant_professors": (
        "**AIML ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (4)**\n"
        "\n"
        "- **Mrs. Sangeetha N** — Assistant Professor *(B.Tech, M.E. (Ph.D))*\n"
        "- **Pasupuleti Rohith Kumar** — Assistant Professor *(B.Tech, M.Tech.)*\n"
        "- **Kavya A D** — Assistant Professor *(B.Tech, M.Tech.)*\n"
        "- **Shilpa Devaraddi** — Assistant Professor *(B.Tech, M.Tech.)*"
    ),
    "aiml_professors": (
        "**AIML ವಿಭಾಗ — ಮುಖ್ಯಸ್ಥರು, ಪ್ರಾಧ್ಯಾಪಕರು ಮತ್ತು ಸಹ-ಪ್ರಾಧ್ಯಾಪಕರು (3)**\n"
        "\n"
        "- **Prof. Shreyas Shivananjappa** — Head *(B.E., M.Tech., M.E.M., (Ph.D))*\n"
        "- **Dr. M.S. Nagananda** — Professor *(B.E., M.Tech., Ph.D)*\n"
        "- **Dr. Sanjana Prasad** — Associate Professor *(B.E., M.E., Ph.D)*"
    ),
    "aiml_non_teaching": (
        "**AIML ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (2)**\n"
        "\n"
        "- **Banu Priya** — Lab Instructor\n"
        "- **Mr. Manjunath Tambur** — Attender"
    ),
    "aiml_faculty": (
        "**AIML ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (7)**\n"
        "- **Prof. Shreyas Shivananjappa** — Head *(B.E., M.Tech., M.E.M., (Ph.D))*\n"
        "- **Dr. M.S. Nagananda** — Professor *(B.E., M.Tech., Ph.D)*\n"
        "- **Dr. Sanjana Prasad** — Associate Professor *(B.E., M.E., Ph.D)*\n"
        "- **Mrs. Sangeetha N** — Assistant Professor *(B.Tech, M.E. (Ph.D))*\n"
        "- **Pasupuleti Rohith Kumar** — Assistant Professor *(B.Tech, M.Tech.)*\n"
        "- **Kavya A D** — Assistant Professor *(B.Tech, M.Tech.)*\n"
        "- **Shilpa Devaraddi** — Assistant Professor *(B.Tech, M.Tech.)*\n"
        "\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (2)**\n"
        "- **Banu Priya** — Lab Instructor\n"
        "- **Mr. Manjunath Tambur** — Attender\n"
        "\n"
        "**ಇಮೇಲ್:** hodaiml@aiems.edu.in"
    ),
    "civil_hod": (
        "**Civil ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ಅಕ್ಷತಾ ಆನಂದ್ ಮುಲಗುಂದ *(Associate Professor & HOD)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** B.E., M.Tech., Ph.D\n"
        "- **ಇಮೇಲ್:** hodcv@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "civil_assistant_professors": (
        "**Civil ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (5)**\n"
        "\n"
        "- **Mr. M Rudramurthy** — Assistant Professor *(B.E. (Civil), M.E. (Geo Technical))*\n"
        "- **Mrs. Arpitha G.C** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Rashmi B M** — Assistant Professor *(B.E, M.Tech.)*\n"
        "- **Ms. Rakshitha G** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Prasad K N** — Assistant Professor *(B.E, M.Tech (Structures))*"
    ),
    "civil_professors": (
        "**Civil ವಿಭಾಗ — ಪ್ರಾಧ್ಯಾಪಕರು ಮತ್ತು ಅತಿಥಿ ಅಧ್ಯಾಪಕರು (4)**\n"
        "\n"
        "- **Dr. Santosh Murnal** — Professor, Principal *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Akshata Anand Mulgund** — Head of the Department, Associate Professor *(B.E., M.Tech., Ph.D)*\n"
        "- **Ms. Deepika K P** — Professor *(B.E. (Civil), M.Tech. (Structural), (Ph.D))*\n"
        "- **Dr. Mallikarjuna Ujjini** — Guest Faculty *(B.Sc, M.Sc, Ph.D.)*"
    ),
    "civil_non_teaching": (
        "**Civil ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (3)**\n"
        "\n"
        "- **Kadiravan** — Foreman\n"
        "- **Shivamurthaiah** — Foreman\n"
        "- **Lakshman** — Attender"
    ),
    "civil_faculty": (
        "**Civil ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (9)**\n"
        "- **Dr. Santosh Murnal** — Professor, Principal *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Akshata Anand Mulgund** — Head of the Department, Associate Professor *(B.E., M.Tech., Ph.D)*\n"
        "- **Ms. Deepika K P** — Professor *(B.E. (Civil), M.Tech. (Structural), (Ph.D))*\n"
        "- **Dr. Mallikarjuna Ujjini** — Guest Faculty *(B.Sc, M.Sc, Ph.D.)*\n"
        "- **Mr. M Rudramurthy** — Assistant Professor *(B.E. (Civil), M.E. (Geo Technical))*\n"
        "- **Mrs. Arpitha G.C** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ms. Rashmi B M** — Assistant Professor *(B.E, M.Tech.)*\n"
        "- **Ms. Rakshitha G** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Prasad K N** — Assistant Professor *(B.E, M.Tech (Structures))*\n"
        "\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (3)**\n"
        "- **Kadiravan** — Foreman\n"
        "- **Shivamurthaiah** — Foreman\n"
        "- **Lakshman** — Attender\n"
        "\n"
        "**ಇಮೇಲ್:** hodcv@aiems.edu.in"
    ),
    "ece_hod": (
        "**ECE ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ವೀರೇಶ್ ಪಾಟೀಲ್ *(Professor & Head)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** B.E, M.Tech, Ph.D\n"
        "- **ಇಮೇಲ್:** hodece@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 4:15"
    ),
    "ece_assistant_professors": (
        "**ECE ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (9)**\n"
        "\n"
        "- **Dr. Anitha N** — Assistant Professor *(B.E, M.Tech, Ph.D)*\n"
        "- **Prof. Madhusudan S** — Assistant Professor *(B.E, M.Tech (Ph.D))*\n"
        "- **Prof. Rekha S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Prof. Rashmi S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Prof. Chethana S** — Assistant Professor *(M.Tech (Ph.D))*\n"
        "- **Prof. Jayaprasad K M** — Assistant Professor *(M.Tech)*\n"
        "- **Prof. Chethankumara Siddaraju** — Assistant Professor *(M.Tech)*\n"
        "- **Prof. Vasanth Kumar Reddy G** — Assistant Professor *(B.E, M.Tech (Ph.D))*\n"
        "- **Prof. Poornima S** — Assistant Professor *(B.E., M.Tech.)*"
    ),
    "ece_professors": (
        "**ECE ವಿಭಾಗ — ಪ್ರಾಧ್ಯಾಪಕರು (3)**\n"
        "\n"
        "- **Dr. Veeresh Patil** — Professor & Head *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Pratibhadevi T** — Professor *(B.E, M.Tech, Ph.D)*\n"
        "- **Mr. Prashanth Katageri** — Professor of Practice *(M.Tech)*"
    ),
    "ece_non_teaching": (
        "**ECE ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (4)**\n"
        "\n"
        "- **Nagaraj Shastri** — Lab Instructor / Electrician\n"
        "- **Prabhu** — Asst. Instructor / Asst. Electrician\n"
        "- **Siddalingesh Jalageri** — Lab Instructor *(Diploma)*\n"
        "- **Mallapa** — Attender *(SSLC)*"
    ),
    "ece_faculty": (
        "**ECE ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (12)**\n"
        "- **Dr. Veeresh Patil** — Professor & Head *(B.E, M.Tech, Ph.D)*\n"
        "- **Dr. Pratibhadevi T** — Professor *(B.E, M.Tech, Ph.D)*\n"
        "- **Mr. Prashanth Katageri** — Professor of Practice *(M.Tech)*\n"
        "- **Dr. Anitha N** — Assistant Professor *(B.E, M.Tech, Ph.D)*\n"
        "- **Prof. Madhusudan S** — Assistant Professor *(B.E, M.Tech (Ph.D))*\n"
        "- **Prof. Rekha S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Prof. Rashmi S** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Prof. Chethana S** — Assistant Professor *(M.Tech (Ph.D))*\n"
        "- **Prof. Jayaprasad K M** — Assistant Professor *(M.Tech)*\n"
        "- **Prof. Chethankumara Siddaraju** — Assistant Professor *(M.Tech)*\n"
        "- **Prof. Vasanth Kumar Reddy G** — Assistant Professor *(B.E, M.Tech (Ph.D))*\n"
        "- **Prof. Poornima S** — Assistant Professor *(B.E., M.Tech.)*\n"
        "\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (4)**\n"
        "- **Nagaraj Shastri** — Lab Instructor / Electrician\n"
        "- **Prabhu** — Asst. Instructor / Asst. Electrician\n"
        "- **Siddalingesh Jalageri** — Lab Instructor *(Diploma)*\n"
        "- **Mallapa** — Attender *(SSLC)*\n"
        "\n"
        "**ಇಮೇಲ್:** hodece@aiems.edu.in"
    ),
    "ise_hod": (
        "**ISE ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ಬಿ.ಐ.ಡಿ. ಕುಮಾರ್ *(HOD, Professor)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** B.E (CSE), M.Tech (CSE), Executive MBA (BA & EMS), Ph.D (CSE)\n"
        "- **ಇಮೇಲ್:** hodise@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "ise_assistant_professors": (
        "**ISE ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (6)**\n"
        "\n"
        "- **Prof. Naganagouda K H** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Gobinath D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Kavya A D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Uttham H** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Rimpi D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Krantikumar R Bhure** — Assistant Professor *(B.Tech, M.Tech)*"
    ),
    "ise_professors": (
        "**ISE ವಿಭಾಗ — ಪ್ರಾಧ್ಯಾಪಕರು (2)**\n"
        "\n"
        "- **Dr. B I D Kumar** — HOD, Professor *(B.E (CSE), M.Tech (CSE), Executive MBA (BA & EMS), Ph.D (CSE))*\n"
        "- **Dr. Rajasekharaiah K M** — Professor *(B.E (CSE), M.Tech (CSE), M.Phil (CSE), PGDIT, Ph.D (CSE))*"
    ),
    "ise_non_teaching": (
        "**ISE ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (2)**\n"
        "\n"
        "- **Soubhaghyalakshmi Math** — Lab Instructor *(Diploma in CSE)*\n"
        "- **Vismaya** — Lab Instructor *(B.E in CSE)*"
    ),
    "ise_faculty": (
        "**ISE ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (8)**\n"
        "- **Dr. B I D Kumar** — HOD, Professor *(B.E (CSE), M.Tech (CSE), Executive MBA (BA & EMS), Ph.D (CSE))*\n"
        "- **Dr. Rajasekharaiah K M** — Professor *(B.E (CSE), M.Tech (CSE), M.Phil (CSE), PGDIT, Ph.D (CSE))*\n"
        "- **Prof. Naganagouda K H** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Gobinath D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Kavya A D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Uttham H** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Prof. Rimpi D** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "- **Krantikumar R Bhure** — Assistant Professor *(B.Tech, M.Tech)*\n"
        "\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (2)**\n"
        "- **Soubhaghyalakshmi Math** — Lab Instructor *(Diploma in CSE)*\n"
        "- **Vismaya** — Lab Instructor *(B.E in CSE)*\n"
        "\n"
        "**ಇಮೇಲ್:** hodise@aiems.edu.in"
    ),
    "mech_hod": (
        "**Mechanical ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ರಾಜೇಶ್ವರ್ ಕಡದೇವರಮಠ *(HOD)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** M.E, Ph.D\n"
        "- **ಇಮೇಲ್:** hodme@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "mech_assistant_professors": (
        "**Mechanical ವಿಭಾಗ — ಸಹಾಯಕ ಪ್ರಾಧ್ಯಾಪಕರು (7)**\n"
        "\n"
        "- **Mr. Kari Ramakrishna** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Nagappa Pattanashetti** — Assistant Professor *(B.E, M.Tech (Ph.D.))*\n"
        "- **Mr. Manjunath K** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Kotresh U** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ayushkumar Salimath** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Rohan Vaijapur** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mrs. Akarsha Kadadevarmath** — Assistant Professor *(B.E, M.Tech)*"
    ),
    "mech_professors": (
        "**Mechanical ವಿಭಾಗ — HOD & ಸಹ-ಪ್ರಾಧ್ಯಾಪಕರು (2)**\n"
        "\n"
        "- **Dr. Rajeshwar Kadadevaramath** — HOD *(M.E, Ph.D)*\n"
        "- **Dr. Vinod Kumar Biradar** — Associate Professor *(B.E., M.Tech, Ph.D.)*"
    ),
    "mech_non_teaching": (
        "**Mechanical ವಿಭಾಗ — ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (3)**\n"
        "\n"
        "- **Abhijit D S** — Instructor *(08 Years Experience)*\n"
        "- **Santosh E** — Asst Instructor\n"
        "- **Mahantesh Gundappa Kumbar** — Attender"
    ),
    "mech_faculty": (
        "**Mechanical ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (9)**\n"
        "- **Dr. Rajeshwar Kadadevaramath** — HOD *(M.E, Ph.D)*\n"
        "- **Dr. Vinod Kumar Biradar** — Associate Professor *(B.E., M.Tech, Ph.D.)*\n"
        "- **Mr. Kari Ramakrishna** — Assistant Professor *(B.E, M.Tech, (Ph.D))*\n"
        "- **Mr. Nagappa Pattanashetti** — Assistant Professor *(B.E, M.Tech (Ph.D.))*\n"
        "- **Mr. Manjunath K** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Kotresh U** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Ayushkumar Salimath** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mr. Rohan Vaijapur** — Assistant Professor *(B.E, M.Tech)*\n"
        "- **Mrs. Akarsha Kadadevarmath** — Assistant Professor *(B.E, M.Tech)*\n"
        "\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (3)**\n"
        "- **Abhijit D S** — Instructor *(08 Years Experience)*\n"
        "- **Santosh E** — Asst Instructor\n"
        "- **Mahantesh Gundappa Kumbar** — Attender\n"
        "\n"
        "**ಇಮೇಲ್:** hodme@aiems.edu.in"
    ),
    "mba_hod": (
        "**MBA ವಿಭಾಗದ ಮುಖ್ಯಸ್ಥರು (HOD)**\n"
        "- **ಹೆಸರು:** ಡಾ. ಮಂಜುನಾಥ್ ಎಸ್ *(Professor & Head)*\n"
        "- **ವಿದ್ಯಾರ್ಹತೆ:** MBA, Ph.D.\n"
        "- **ಇಮೇಲ್:** principal@aiems.edu.in\n"
        "- **ಕಚೇರಿ ಸಮಯ:** ಸೋಮ–ಶುಕ್ರ, ಬೆಳಿಗ್ಗೆ 9:00 – ಸಂಜೆ 5:00"
    ),
    "mba_faculty": (
        "**MBA ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (9)**\n"
        "- **Dr. Manjunath S** — Professor & Head *(MBA, Ph.D.)*\n"
        "- **Prof. John Bruno** — Assistant Professor *(B.E., MBA, (Ph.D.))*\n"
        "- **Mrs. Neelam R. Patil** — Assistant Professor *(B.Com, MBA, (Ph.D.))*\n"
        "- **Mr. Kiran Suraj** — Assistant Professor *(MBA, (Ph.D.))*\n"
        "- **Mrs. Shruthi A** — Assistant Professor *(B.Com, MBA)*\n"
        "- **Mr. Rohitheshwar L** — Assistant Professor *(MBA, (Ph.D.))*\n"
        "- **Prof. Vaibhav S Arwade** — Assistant Professor *(B.Com CS, M.Com CS, PGDBA, (Ph.D.))*\n"
        "- **Mrs. Rashmi Koti** — Assistant Professor\n"
        "- **Ms. Dhanushree R** — Assistant Professor\n\n"
        "**ಸಂದರ್ಶಕ ಅಧ್ಯಾಪಕರು ಮತ್ತು ಉದ್ಯಮ ತಜ್ಞರು (4)**\n"
        "- **Dr. Lakshmanan Paul Rajan** — Professor *(Visiting, IIM B Alumnus)*\n"
        "- **Dr. C Panduranga Bhatta** — Professor *(Visiting, Retired Professor IIM C)*\n"
        "- **Ms. Kavitha Lakshminarayan** — Professor of Practice *(HR.com)*\n"
        "- **Mr. Nanda Jogi** — Industry Expert *(Strategy Consultant)*\n\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (1)**\n"
        "- **Mrs. Soubhagyamma** — Attender"
    ),
    "basic_science_faculty": (
        "**Basic Science ವಿಭಾಗ — ಬೋಧಕ ಅಧ್ಯಾಪಕರು (15)**\n"
        "- **Prof. Shreyas Shivananjappa** — Head *(B.E., M.Tech., M.E.M., (Ph.D))*\n"
        "- **Dr. Chethan Rao** — Associate Professor *(M.Sc., Ph.D)*\n"
        "- **Dr. Kusuma K B** — Associate Professor *(M.Sc., Ph.D)*\n"
        "- **Mr. Siddaramanna** — Assistant Professor *(B.Sc, M.Sc)*\n"
        "- **Mr. Rakesh B.R** — Assistant Professor *(B.Sc, M.Sc)*\n"
        "- **Ms. Roopini B M** — Assistant Professor *(M.Sc., B.Ed)*\n"
        "- **Ms. Keerthana R K** — Assistant Professor *(M.Sc.)*\n"
        "- **Ms. Smitha Patil** — Assistant Professor *(M.Sc)*\n"
        "- **Mrs. Lavanya S** — Assistant Professor *(B.Sc, M.Sc)*\n"
        "- **Ms. Rekha G M** — Assistant Professor *(B.Sc., M.Sc.)*\n"
        "- **Ms. Prarthana H S** — Assistant Professor *(B.Sc., M.Sc.)*\n"
        "- **Ms. Soumya Teggi** — Assistant Professor *(B.Sc., M.Sc.)*\n"
        "- **Mr. Prakash** — Assistant Professor *(B.Sc, M.Sc)*\n"
        "- **Ms. Dakshatha J** — Assistant Professor *(B.Sc, M.Sc)*\n"
        "- **Ms. Prathiksha C I** — Assistant Professor *(B.Sc, M.Sc)*\n\n"
        "**ಬೋಧಕೇತರ ಸಿಬ್ಬಂದಿ (2)**\n"
        "- **Mr. Varuan** — Lab Instructor *(MCA)*\n"
        "- **Mr. Manjunath Tambur** — Attender"
    ),
    "admin_staff": (
        "**AIEMS ಆಡಳಿತ ವಿಭಾಗದ ಸಿಬ್ಬಂದಿ (10)**\n\n"
        "- **Dr. Pradeep N E** — HR\n"
        "- **Lakshmi H P** — PA to Principal *(Principal Office)*\n"
        "- **Vishwas** — FDA\n"
        "- **Karthik** — FDA\n"
        "- **Ravindra** — SDA\n"
        "- **Sandeep Kumar** — SDA\n"
        "- **Vijayalakshmi** — SDA\n"
        "- **Parvathi K M** — Receptionist & Admission\n"
        "- **Satish** — Attender\n"
        "- **Guruprasad** — Attender"
    ),
    "hods": (
        "**ವಿಭಾಗ ಮುಖ್ಯಸ್ಥರು (HODs)**\n"
        "\n"
        "- **CSE:** ಡಾ. ಮಹಂತೇಶ್ ಮಠಪತಿ *(hodcse@aiems.edu.in)*\n"
        "- **AIML:** ಪ್ರೊ. ಶ್ರೇಯಸ್ ಶಿವನಂಜಪ್ಪ *(hodaiml@aiems.edu.in)*\n"
        "- **Civil:** ಡಾ. ಅಕ್ಷತಾ ಆನಂದ್ ಮುಲಗುಂದ *(hodcv@aiems.edu.in)*\n"
        "- **ECE:** ಡಾ. ವೀರೇಶ್ ಪಾಟೀಲ್ *(hodece@aiems.edu.in)*\n"
        "- **ISE:** ಡಾ. ಬಿ.ಐ.ಡಿ. ಕುಮಾರ್ *(hodise@aiems.edu.in)*\n"
        "- **Mechanical:** ಡಾ. ರಾಜೇಶ್ವರ್ ಕಡದೇವರಮಠ *(hodme@aiems.edu.in)*\n"
        "- **MBA:** ಡಾ. ಮಂಜುನಾಥ್ ಎಸ್ *(principal@aiems.edu.in)*\n"
        "- **Basic Science:** ಪ್ರೊ. ಶ್ರೇಯಸ್ ಶಿವನಂಜಪ್ಪ *(principal@aiems.edu.in)*"
    ),
    "location_address": (
        "AIEMS ವಿಳಾಸ: **ಬಿಡದಿ ಇಂಡಸ್ಟ್ರಿಯಲ್ ಟೌನ್, ರಾಮನಗರ, ಟೊಯೋಟಾ ಕಿರ್ಲೋಸ್ಕರ್ ಮೋಟಾರ್ಸ್ ರಸ್ತೆ ಹತ್ತಿರ, "
        "ಬೆಂಗಳೂರು, ಕರ್ನಾಟಕ – 562109**."
    ),
    "contact_details": (
        "**AIEMS ಅಧಿಕೃತ ಸಂಪರ್ಕ ವಿವರಗಳು**\n\n"
        "**ಸಾಮಾನ್ಯ / B.E. & MBA**\n"
        "- ಫೋನ್: +91 9036568150, +91 9141201831\n"
        "- ಇಮೇಲ್: principal@aiems.edu.in\n\n"
        "**Diploma / Polytechnic**\n"
        "- ಫೋನ್: +91 9141201834\n"
        "- ಇಮೇಲ್: aiemspolytechnic@gmail.com\n\n"
        "**ಪ್ಲೇಸ್‌ಮೆಂಟ್**\n"
        "- ಇಮೇಲ್: aiemstpo@gmail.com\n\n"
        "**ಗ್ರಂಥಾಲಯ**\n"
        "- ಫೋನ್: +91 9986676800, +91 7676922581\n"
        "- ಇಮೇಲ್: librarian@aiems.edu.in"
    ),
    "social_and_links": (
        "AIEMS ಸಾಮಾಜಿಕ ಜಾಲತಾಣಗಳು: Instagram (@aiems_bengaluru), X (@AmrutaBidadi), Facebook. "
        "ಇತರ ಲಿಂಕ್‌ಗಳು: Academic Calendar, AMRUTA VAANi, VTU Syllabus, ಮತ್ತು Student ERP Login."
    ),
}


def format_bilingual_answer(
    english_answer: str,
    topic_id: str | None,
    lang: ReplyLang,
    overridden: bool = False,
) -> str:
    """Returns English, Kannada, or English + Kannada based on `lang`."""
    if lang in {"en", "hi"}:
        return english_answer

    kn_text = None if overridden else (KANNADA_ANSWERS.get(topic_id) if topic_id else None)
    if kn_text is None:
        if topic_id == "__fallback__":
            kn_text = KANNADA_FALLBACK
        else:
            # Live-edited or newly uploaded doc has no static translation yet: stay 100% honest!
            return (
                f"{KANNADA_LIVE_UPDATE_PREFIX}\n{english_answer}"
                if lang == "kn"
                else f"**English:**\n{english_answer}\n\n**ಕನ್ನಡ:**\n{KANNADA_LIVE_UPDATE_PREFIX}"
            )

    if lang == "kn":
        return kn_text
    return f"**English:**\n{english_answer}\n\n**ಕನ್ನಡ:**\n{kn_text}"

"""Query normalization & dynamic fuzzy spell-correction for AURA.

Handles:
- Incomplete spellings & SMS shorthand (e.g. "hstl", "plcmnts", "admsn", "whr", "wht")
- Gen-Z / casual filler slang (e.g. "frfr", "ngl", "lowkey", "bro", "vibe", "spill the tea")
- Typos matched dynamically against the indexed AIEMS knowledge-base vocabulary
  using Python's SequenceMatcher / get_close_matches (zero extra dependencies).

Important: Normalization ONLY cleans the user's question before semantic embedding
and retrieval — it never fabricates answers or bypasses the out-of-scope guard.
"""

import difflib
import re

# Casual filler / Gen-Z slang tokens that add noise to embeddings
_FILLER_TOKENS = {
    "fr", "frfr", "ngl", "tbh", "imo", "imho", "idk", "lowkey", "highkey",
    "bro", "bruh", "sis", "fam", "bestie", "yo", "hey", "hi", "hello", "sup",
    "pls", "plz", "plss", "plzz", "rn", "af", "deadass", "cap", "nocap",
    "bet", "lit", "fire", "goated", "bussin", "sus", "vibe", "vibes", "tea",
    "spill", "real", "actually", "literally", "basically", "just", "gimme",
    "lemme", "yall", "lol", "lmao", "omg", "btw", "fyi", "ok", "okay", "hmm",
    "uh", "um", "k", "kk", "dude", "man", "guys",
    # Kanglish / Romanized Kannada filler particles
    "na", "da", "ge", "annu", "alli", "bagge", "heli", "kodi", "madi", "solpa",
    "swalpa", "nange", "nanage", "nimma", "namma", "idu", "enu", "yenu", "andre",
    "kuda", "bittu", "yaav", "yav",
}

# Domain-aware shorthand, SMS contractions, and common misspellings
_ALIAS_MAP: dict[str, str] = {
    # Question / grammar shorthand
    "wt": "what",
    "wht": "what",
    "wat": "what",
    "whr": "where",
    "wher": "where",
    "ware": "where",
    "hw": "how",
    "hows": "how is",
    "whos": "who is",
    "wen": "when",
    "r": "are",
    "u": "you",
    "ur": "your",
    "d": "the",
    "da": "the",
    "2": "to",
    "4": "for",
    "thru": "through",
    "tro": "through",
    "via": "through",
    "abt": "about",
    "bout": "about",
    "n": "and",
    "w": "with",
    "nd": "and",
    "dis": "this",
    "dat": "that",
    "dem": "them",
    "der": "there",
    "dere": "there",
    "bcoz": "because",
    "cuz": "because",
    "cos": "because",
    "info": "information",
    "det": "details",
    "dtls": "details",
    "deets": "details",
    "deet": "details",
    "tellme": "tell me",
    "wanna": "want to",
    "gonna": "going to",
    "gud": "good",
    "gd": "good",
    "nyc": "nice",
    "grt": "great",
    "avg": "average",
    "max": "highest",
    "hai": "is",
    "kya": "what",
    "kitna": "how much",
    "kaha": "where",
    "kidhar": "where",
    "batao": "tell",
    "bolo": "tell",
    # Common Hindi & Kannada transliterated question helpers
    "kahan": "where",
    "kitni": "how much",
    "kaisa": "how is",
    "kaise": "how",
    "kab": "when",
    "milta": "available",
    "eshtu": "how much",
    "yeshtu": "how much",
    "yestu": "how much",
    "estu": "how much",
    "ellide": "where",
    "ellidhe": "where",
    "yellide": "where",
    "yellidhe": "where",
    "yavaga": "when",
    "yavag": "when",
    "yaaru": "who",
    "yaru": "who",
    "yavudu": "what",
    "yavdu": "what",
    "ideya": "available",
    "idya": "available",
    "idheya": "available",
    "idhe": "is available",
    "hege": "how",
    "hegidhe": "how is",
    "shulka": "fees",
    "shulk": "fees",
    "feesu": "fees",
    "feezu": "fees",
    "fisu": "fees",
    "mahiti": "details",
    "maahiti": "details",
    "vivara": "details",
    "vivaragalu": "details",
    "niyama": "rules",
    "niyamagalu": "rules",
    "samaya": "timings",
    "daakhala": "admission",
    "dakhale": "admission",
    "pravesha": "admission",
    "pravesh": "admission",
    "arhate": "eligibility",
    "arhata": "eligibility",
    "vilasa": "address",
    "samparka": "contact",
    "pranshupala": "principal",
    "granthalaya": "library",
    "saarige": "transport",
    "bussu": "bus",
    "hostellu": "hostel",
    "korsu": "courses",
    "coursegalu": "courses",
    "seetu": "seats",
    "seetugalu": "seats",
    "vidyarthivetana": "scholarship",
    # College domain abbreviations & common typos
    "clg": "college",
    "clge": "college",
    "colg": "college",
    "collge": "college",
    "colege": "college",
    "colleg": "college",
    "uni": "university",
    "inst": "institute",
    "cmps": "campus",
    "cmpus": "campus",
    "campas": "campus",
    "amrut": "amruta",
    "amrutha": "amruta",
    "aeims": "aiems",
    "aiem": "aiems",
    "aims": "aiems",
    # Courses & departments
    "crs": "courses",
    "crse": "course",
    "crses": "courses",
    "cours": "courses",
    "curses": "courses",
    "corse": "course",
    "corses": "courses",
    "subj": "subjects",
    "subjs": "subjects",
    "prg": "program",
    "prgm": "program",
    "prog": "program",
    "progs": "programs",
    "dept": "department",
    "depts": "departments",
    "dpt": "department",
    "dprtmnt": "department",
    "departmnt": "department",
    "brnch": "branch",
    "brnchs": "branches",
    "brnches": "branches",
    "branchs": "branches",
    "btech": "B.E.",
    "be": "B.E.",
    "ug": "B.E. undergraduate",
    "engg": "engineering",
    "eng": "engineering",
    "engn": "engineering",
    "enginering": "engineering",
    "cs": "computer science CSE",
    "cse": "computer science CSE",
    "ise": "information science ISE",
    "ece": "electronics communication ECE",
    "ec": "electronics communication ECE",
    "mech": "mechanical engineering",
    "mch": "mechanical engineering",
    "civ": "civil engineering",
    "cvl": "civil engineering",
    "aiml": "artificial intelligence machine learning AIML",
    "ai": "artificial intelligence AIML",
    "ml": "machine learning AIML",
    "mtech": "M.Tech postgraduate",
    "mt": "M.Tech postgraduate",
    "mba": "MBA postgraduate management",
    "dip": "diploma polytechnic",
    "dplma": "diploma polytechnic",
    "diploma": "diploma polytechnic",
    "poly": "polytechnic diploma",
    "pg": "postgraduate",
    "gh": "girls hostel",
    "bh": "boys hostel",
    "tpo": "placement director training placements",
    "amt": "fees amount",
    "cap": "capacity intake",
    "est": "established year",
    "estd": "established year",
    "mob": "phone mobile number",
    "ig": "instagram social media",
    "insta": "instagram social media",
    "fb": "facebook social media",
    "twtr": "twitter social media",
    "syl": "syllabus",
    "nl": "newsletter",
    "ebk": "e-books library",
    "ejrn": "e-journals library",
    # Admissions & fees
    "adm": "admission",
    "adms": "admissions",
    "admsn": "admission",
    "admsns": "admissions",
    "admisn": "admission",
    "admissn": "admission",
    "admision": "admission",
    "enroll": "admission apply",
    "enrol": "admission apply",
    "join": "admission apply",
    "cet": "KCET",
    "kcet": "KCET",
    "comed": "COMEDK",
    "comedk": "COMEDK",
    "pgcet": "PGCET",
    "kmat": "KMAT",
    "intake": "approved intake seats",
    "seats": "approved intake seats",
    "seat": "approved intake seats",
    "naac": "NAAC B++ accreditation",
    "accred": "NAAC B++ accreditation",
    "accreditation": "NAAC B++ accreditation",
    "phd": "Ph.D research programme",
    "research": "Ph.D research Amruta-Samshodhana",
    "curfew": "hostel gate timing rules",
    "timing": "timings",
    "timings": "timings",
    "rules": "rules",
    "rule": "rules",
    "dinner": "dinner canteen",
    "warden": "warden hostel",
    "ragging": "ragging hostel",
    "elig": "eligibility",
    "eligib": "eligibility",
    "eligiblity": "eligibility",
    "elgibility": "eligibility",
    "elgble": "eligible",
    "cutof": "cutoff",
    "cutoffs": "cutoff",
    "rnk": "rank",
    "rnks": "rank",
    "dcet": "DCET lateral entry",
    "gate": "GATE",
    "cmat": "CMAT",
    "sslc": "SSLC 10th",
    "puc": "PUC 12th",
    "route": "route",
    "routes": "routes",
    "librarian": "librarian",
    "opac": "OPAC Koha library",
    "ebooks": "e-books library",
    "ejournals": "e-journals library",
    "feez": "fees",
    "fee": "fees",
    "tution": "tuition fees",
    "tuiton": "tuition fees",
    "cost": "fees",
    "price": "fees",
    "schlr": "scholarship",
    "schlrs": "scholarships",
    "scholr": "scholarship",
    "scholrshp": "scholarship",
    "skolar": "scholarship",
    "scolarship": "scholarship",
    "schlrshp": "scholarship",
    "ssp": "SSP scholarship",
    "nsp": "NSP scholarship",
    # Placements
    "plcmnt": "placement",
    "plcmnts": "placements",
    "placmnt": "placement",
    "placemnt": "placement",
    "placments": "placements",
    "plcment": "placement",
    "plcm": "placement",
    "job": "placements recruiters",
    "jobs": "placements recruiters",
    "pkg": "package LPA",
    "packg": "package LPA",
    "pckg": "package LPA",
    "sal": "salary package LPA",
    "salary": "package LPA",
    "ctc": "package LPA",
    "recrtr": "recruiters",
    "recrtrs": "recruiters",
    "recruters": "recruiters",
    "comps": "companies recruiters",
    "compny": "companies recruiters",
    "cmpny": "companies recruiters",
    "cmpnies": "companies recruiters",
    "hiring": "recruiters placements",
    # Facilities
    "hstl": "hostel",
    "hstls": "hostels",
    "hostl": "hostel",
    "hostelz": "hostel",
    "hst": "hostel",
    "dorm": "hostel",
    "dorms": "hostels",
    "lib": "library",
    "libry": "library",
    "libary": "library",
    "librry": "library",
    "books": "library",
    "trnsprt": "transport",
    "transprt": "transport",
    "tranport": "transport",
    "buss": "bus transport",
    "bus": "bus transport",
    "buses": "bus transport",
    "shutle": "shuttle transport",
    "cantn": "canteen",
    "cntn": "canteen",
    "cafeteria": "canteen",
    "food": "canteen food",
    "mess": "hostel canteen food",
    "wifi": "Wi-Fi internet",
    "net": "internet Wi-Fi",
    "labs": "laboratories",
    "lab": "laboratory",
    "sprt": "sports",
    "sprts": "sports",
    "gym": "sports",
    "facil": "facilities",
    "fclties": "facilities",
    "facilit": "facilities",
    "facilties": "facilities",
    "facilites": "facilities",
    "amen": "facilities amenities",
    # Location & contact
    "loc": "location address",
    "locn": "location address",
    "loctn": "location address",
    "locatn": "location address",
    "addr": "address location",
    "addrs": "address location",
    "adrs": "address location",
    "map": "location address",
    "cntct": "contact",
    "contct": "contact",
    "cnt": "contact",
    "phn": "phone",
    "ph": "phone",
    "fone": "phone",
    "num": "phone number",
    "no": "number",
    "eml": "email",
    "mail": "email",
    "id": "email",
    "prncpl": "principal",
    "princi": "principal",
    "hod": "HOD department head",
    "hods": "HOD department head",
    "fac": "faculty",
    "faclty": "faculty",
    "asst": "assistant",
    "assist": "assistant",
    "assoc": "associate",
    "prof": "professor",
    "profs": "professors",
    "tchr": "faculty",
    "tchrs": "faculty",
    "cal": "calendar",
    "calndr": "calendar",
    "evnt": "events",
    "evnts": "events",
    "syllbs": "syllabus",
    "sylbs": "syllabus",
}

# Short/ambiguous words that must never be fuzzy-replaced (prevents turning "mars" into "mba"!)
_PROTECTED_TERMS = {
    "mars", "moon", "nasa", "fifa", "cake", "pizza", "cricket", "football",
    "movie", "song", "game", "gta", "minecraft", "pubg", "submarine", "ocean",
    "spaceship", "rocket", "alien", "pool", "olympic", "swimming", "diving",
    "bitcoin", "crypto", "stock", "weather", "rain", "delhi", "mumbai", "london",
    "much", "many", "more", "most", "such", "from", "with", "have", "what", "when",
    "parking", "park", "guaranteed", "guarantee", "ragging", "mandatory", "wifi",
    "karnataka", "bengaluru", "bangalore", "bidadi", "state", "india", "city",
    "private", "government", "govt", "autonomous", "affiliated", "approved",
    "recognized", "located", "location", "near", "distance", "rural", "urban",
    "there", "this", "these", "those", "here", "where", "which", "best", "good",
    "safe", "free", "available", "worth", "join", "study", "college", "university",
    "dean", "academics", "academic", "campus", "student", "students", "years",
    "branch", "branches", "seats", "boys", "girls", "night", "morning", "today",
    "online", "offline", "dress", "code", "uniform", "timing", "timings", "hours",
    "open", "closed", "close", "exam", "exams", "result", "results", "sports",
}


# Multi-word slang phrases stripped cleanly before token-level normalization
_SLANG_PHRASES = [
    "spill the tea",
    "spill d tea",
    "give me the tea",
    "tell me everything about",
    "no cap",
    "for real",
    "on god",
    "real talk",
]

# Multi-word travel / directions phrasings mapped to combined address + transit retrieval terms
_DIRECTIONS_PHRASE_RE = re.compile(
    r"\b("
    r"how\s+(?:do\s+i|can\s+i|to)\s+(?:reach|get\s+to|go\s+to|come\s+to|travel\s+to|commute\s+to)|"
    r"way\s+to\s+(?:reach|get\s+to|go\s+to|the\s+college|college|aiems|campus)|"
    r"directions?\s+to|route\s+to\s+(?:college|aiems|campus)|"
    r"nearest\s+(?:railway|train|metro|bus)\s+(?:station|stop)|"
    r"hege\s+(?:hogodu|hogbeku|barodu|barbeku)|"
    r"kaise\s+(?:pahuche|pahunchu|jaye|jaun)"
    r")\b",
    re.IGNORECASE,
)

_OOS_GUARD_RE = re.compile(
    r"\b(mars|marz|moon|nasa|fifa|cake|pizza|recipe|submarine|spaceship|rocket|alien|bitcoin|crypto)\b",
    re.IGNORECASE,
)


def build_vocab_from_texts(texts: list[str]) -> set[str]:
    """Extracts lowercase domain vocabulary words (len >= 4) from indexed KB chunks."""
    vocab: set[str] = set()
    for text in texts:
        for word in re.findall(r"[a-zA-Z]{4,}", text.lower()):
            vocab.add(word)
    return vocab


# Common Kannada & Hindi Unicode keywords mapped to English BEFORE ASCII cleanup
# so voice input in kn-IN / hi-IN understands core campus queries cleanly.
_INDIC_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    # Kannada
    ("ಶುಲ್ಕ", "fees"), ("ಫೀಸ್", "fees"), ("ಹಾಸ್ಟೆಲ್", "hostel"), ("ಬಸ್", "bus"),
    ("ಸಾರಿಗೆ", "transport"), ("ಗ್ರಂಥಾಲಯ", "library"), ("ಲೈಬ್ರರಿ", "library"),
    ("ಪ್ಲೇಸ್‌ಮೆಂಟ್", "placements"), ("ಪ್ಲೇಸ್ಮೆಂಟ್", "placements"), ("ಪ್ರವೇಶ", "admission"),
    ("ಕೋರ್ಸ್", "courses"), ("ಅರ್ಹತೆ", "eligibility"), ("ಕಟ್ಆಫ್", "cutoff"),
    ("ವಿಳಾಸ", "address"), ("ಸಂಪರ್ಕ", "contact"), ("ಪ್ರಾಂಶುಪಾಲ", "principal"),
    ("ವಿದ್ಯಾರ್ಥಿವೇತನ", "scholarship"), ("ಸಿಎಸ್‌ಇ", "cse"), ("ಸಿಎಸ್ಇ", "cse"),
    ("ಎಂಬಿಎ", "mba"), ("ಡಿಪ್ಲೊಮಾ", "diploma"), ("ಬಿಇ", "be"),
    ("ಎಷ್ಟು", "how much"), ("ಎಲ್ಲಿದೆ", "where"), ("ಮಾಹಿತಿ", "details"),
    # Hindi
    ("शुल्क", "fees"), ("फीस", "fees"), ("हॉस्टल", "hostel"), ("छात्रावास", "hostel"),
    ("बस", "bus"), ("परिवहन", "transport"), ("पुस्तकालय", "library"), ("लाइब्रेरी", "library"),
    ("प्लेसमेंट", "placements"), ("प्रवेश", "admission"), ("एडमिशन", "admission"),
    ("कोर्स", "courses"), ("योग्यता", "eligibility"), ("कटऑफ", "cutoff"),
    ("रैंक", "rank"), ("पता", "address"), ("संपर्क", "contact"), ("प्रिंसिपल", "principal"),
    ("छात्रवृत्ति", "scholarship"), ("स्कॉलरशिप", "scholarship"), ("सीएसई", "cse"),
    ("एमबीए", "mba"), ("डिप्लोमा", "diploma"), ("कितना", "how much"), ("कितनी", "how much"),
    ("कहाँ", "where"), ("कहां", "where"), ("जानकारी", "details"),
)


def normalize_query(raw_query: str, vocab: set[str] | None = None) -> str:
    """Expands slang/shorthand and fuzzy-corrects typos against the KB vocabulary."""
    cleaned = raw_query.strip().lower()
    # Translate common Kannada/Hindi voice-transcript keywords before stripping non-ASCII
    for indic, english in _INDIC_REPLACEMENTS:
        if indic in cleaned:
            cleaned = cleaned.replace(indic, f" {english} ")
    # Replace punctuation with spaces while preserving dotted acronyms like b.e. / m.tech
    cleaned = re.sub(r"\bb\.?\s?e\.?(?=\s|$)", " be ", cleaned)
    cleaned = re.sub(r"\bb\.?\s?tech\.?(?=\s|$)", " btech ", cleaned)
    cleaned = re.sub(r"\bm\.?\s?tech\.?(?=\s|$)", " mtech ", cleaned)
    cleaned = re.sub(r"wi-?fi", "wifi", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    for phrase in _SLANG_PHRASES:
        cleaned = cleaned.replace(phrase, " ")

    # Expand natural travel/directions queries so RAG pulls BOTH address & transport docs
    if _DIRECTIONS_PHRASE_RE.search(cleaned) and not _OOS_GUARD_RE.search(cleaned):
        cleaned = _DIRECTIONS_PHRASE_RE.sub(
            " directions location address transport bus shuttle train ", cleaned
        )

    raw_tokens = [t for t in cleaned.split() if t]
    normalized_tokens: list[str] = []

    for token in raw_tokens:
        # Handle stretched letters like "hoooostel" -> "hostel" / "plssss" -> "pls"
        squashed = re.sub(r"(.)\1{2,}", r"\1\1", token)
        single_squashed = re.sub(r"(.)\1{2,}", r"\1", token)

        if token in _FILLER_TOKENS or squashed in _FILLER_TOKENS or single_squashed in _FILLER_TOKENS:
            continue

        if token in _ALIAS_MAP:
            normalized_tokens.append(_ALIAS_MAP[token])
            continue
        if squashed in _ALIAS_MAP:
            normalized_tokens.append(_ALIAS_MAP[squashed])
            continue
        if single_squashed in _ALIAS_MAP:
            normalized_tokens.append(_ALIAS_MAP[single_squashed])
            continue

        # Fuzzy spell-correction strictly against real KB vocabulary + domain alias keys
        if (
            vocab
            and len(token) >= 4
            and not token.isdigit()
            and token not in vocab
            and token not in _PROTECTED_TERMS
        ):
            combined_candidates = list(vocab | set(_ALIAS_MAP.keys()))
            matches = difflib.get_close_matches(
                single_squashed, combined_candidates, n=1, cutoff=0.80
            )
            if not matches and squashed != single_squashed:
                matches = difflib.get_close_matches(
                    squashed, combined_candidates, n=1, cutoff=0.80
                )
            # Prefix-assisted fallback for heavily mangled long words (e.g. "transprotation" -> "transport")
            if not matches and len(single_squashed) >= 7:
                prefix_matches = [
                    w
                    for w in combined_candidates
                    if len(w) >= 6
                    and w[:4] == single_squashed[:4]
                    and difflib.SequenceMatcher(None, single_squashed, w).ratio() >= 0.62
                ]
                if prefix_matches:
                    matches = [
                        max(
                            prefix_matches,
                            key=lambda w: difflib.SequenceMatcher(
                                None, single_squashed, w
                            ).ratio(),
                        )
                    ]
            if matches:
                best = matches[0]
                normalized_tokens.append(_ALIAS_MAP.get(best, best))
                continue

        normalized_tokens.append(token)

    result = " ".join(normalized_tokens).strip()
    return result or raw_query.strip()

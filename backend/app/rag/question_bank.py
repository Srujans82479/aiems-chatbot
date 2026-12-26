"""Comprehensive verified AIEMS Question Bank for AURA.

Covers every single topic and fact from the official AIEMS website & 9-page PDF
with natural, simple, direct human-sounding answers (zero leading numbers, zero
duplicate facts, zero editorial notes) and exhaustive short-form / typo / casual
question iterations.

Real-time editing safeguard:
Each entry specifies `source_file`. If an admin edits or replaces that file in
`backend/knowledge_base/` (or edits `homepageData.ts`), AURA detects the hash
change automatically and falls back to live FAISS retrieval over the edited file
so updates always take effect immediately!
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class QAEntry:
    topic_id: str
    title: str
    source_file: str
    source_url: str
    category: str
    answer: str
    questions: tuple[str, ...]
    required_keywords: tuple[str, ...] = ()
    forbidden_keywords: tuple[str, ...] = ()


QUESTION_BANK: tuple[QAEntry, ...] = (
    # ── 1. INSTITUTION OVERVIEW ────────────────────────────────────────────────
    QAEntry(
        topic_id="about_aiems",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/about-aiems/",
        category="College Information",
        answer=(
            "Amruta Institute of Engineering and Management Sciences (AIEMS) is a private, "
            "co-educational college in Bidadi, Bengaluru, established in 2008 under BVV Sangha, "
            "Bagalkot. It is affiliated with VTU Belagavi, approved by AICTE and the Government "
            "of Karnataka, and accredited with NAAC B++."
        ),
        questions=(
            "about aiems", "tell me about aiems", "what is aiems", "aiems info",
            "aiems details", "college details", "clg info", "clg details", "overview",
            "institution overview", "aiems overview", "full form of aiems",
            "aiems full form", "wt is aiems", "abt aiems", "intro to aiems",
            "describe aiems", "what kind of college is aiems", "is aiems private or government",
            "aiems status", "aiems profile", "college profile", "clg profile",
            "amruta institute", "aeims", "aiems", "about college",
        ),
        forbidden_keywords=("b.e", "btech", "mba", "mtech", "diploma", "fee", "hostel", "library", "bus", "placement", "intake"),
    ),
    QAEntry(
        topic_id="bvvs_trust",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/about-bvss/",
        category="College Information",
        answer=(
            "AIEMS runs under Basaveshwara Veerashaiva Vidya Vardhak Sangha (BVVS), Bagalkot, "
            "a trust managing over 160 institutions across engineering, management, medical, "
            "dental, Ayurveda, pharmacy, law, arts, science, commerce, and pre-university colleges. "
            "It was founded through the vision of Chairman Dr. Veeranna C. Charantimath and the "
            "inspiration of His Holiness Gurubasava Swamiji of Bilur."
        ),
        questions=(
            "bvvs", "about bvvs", "bvv sangha", "b.v.v. sangha", "trust", "college trust",
            "who owns aiems", "who runs aiems", "aiems management", "aiems founder",
            "founders of aiems", "who founded aiems", "chairman", "who is the chairman",
            "veeranna charantimath", "gurubasava swamiji", "parent trust", "bvvs reach",
            "how many colleges under bvvs", "bvvs institutions", "bvv",
        ),
    ),
    QAEntry(
        topic_id="established_year",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/about-aiems/",
        category="College Information",
        answer="AIEMS was established in 2008 in Bengaluru.",
        questions=(
            "when was aiems established", "established year", "estd", "est year",
            "founded year", "when did aiems start", "aiems age", "how old is aiems",
            "year of establishment", "opening year", "started in", "wen ws aiems started",
        ),
    ),
    QAEntry(
        topic_id="affiliation_approval",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/about-aiems/",
        category="College Information",
        answer=(
            "AIEMS is affiliated with Visvesvaraya Technological University (VTU), Belagavi, "
            "and is approved by AICTE (New Delhi) and the Government of Karnataka."
        ),
        questions=(
            "affiliation", "affiliated to", "which university", "is aiems vtu",
            "vtu affiliated", "approved by", "aicte approved", "is aiems aicte approved",
            "government approved", "approvals", "university affiliation", "vtu", "aicte",
            "dte karnataka", "is it autonomous", "autonomous or vtu",
        ),
    ),
    QAEntry(
        topic_id="naac_grade",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/naac/",
        category="Quality & Accreditation",
        answer=(
            "AIEMS is accredited with NAAC B++. You can also view the NAAC certificate, "
            "SSR, IIQA, DVV, and Criterion 1 to 7 documents on the official NAAC page."
        ),
        questions=(
            "naac", "naac grade", "naac rating", "naac accreditation", "accreditation",
            "is aiems naac accredited", "naac score", "what is the naac grade",
            "grade of aiems", "naac certificate", "ssr", "iiqa", "dvv", "iqac",
            "criterion pdf", "accred", "naac b++",
        ),
    ),
    QAEntry(
        topic_id="careers360_rating",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/",
        category="Quality & Accreditation",
        answer="In 2026, Careers360 rated AIEMS AA+ among India's Best Engineering Institutes.",
        questions=(
            "careers360", "careers 360", "ranking", "aiems ranking", "rating",
            "aiems rating", "aa+ rating", "best engineering institute", "awards",
            "careers360 rating", "2026 rating", "nirf",
        ),
    ),
    QAEntry(
        topic_id="campus_area",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/about-aiems/",
        category="College Information",
        answer="The AIEMS campus spans about 14.35 to 14.5 acres surrounded by greenery in Bidadi, Bengaluru.",
        questions=(
            "campus area", "campus size", "how big is aiems", "how many acres",
            "acres", "land area", "area of campus", "aiems acres", "size of college",
            "is campus big", "clg size", "cmps area",
        ),
    ),
    QAEntry(
        topic_id="faculty_student_count",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/college-profile/",
        category="College Information",
        answer="According to the college profile, AIEMS has 8 departments, 118 faculty members, and around 1,320 students.",
        questions=(
            "how many students", "student count", "total students", "number of students",
            "how many faculty", "faculty count", "total faculty", "number of teachers",
            "number of professors", "how many staff", "how many departments",
            "total departments", "college strength", "stud count", "fac count",
        ),
    ),
    QAEntry(
        topic_id="vision",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/vision-mission/",
        category="College Information",
        answer=(
            "AIEMS's vision is to create an engineering institution of global standards "
            "that nurtures world-class students, imbued with human values, who will be trend-setters."
        ),
        questions=(
            "vision", "aiems vision", "college vision", "what is the vision",
            "vision statement", "goal of aiems", "aim of aiems",
        ),
    ),
    QAEntry(
        topic_id="mission",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/vision-mission/",
        category="College Information",
        answer=(
            "AIEMS's mission is to:\n"
            "- Redefine engineering education to fulfil tomorrow's needs.\n"
            "- Build a world-class engineering and management institute that sets a benchmark.\n"
            "- Attract the best faculty interested in education and research.\n"
            "- Help students bring out their inner strengths and become responsive global citizens."
        ),
        questions=(
            "mission", "aiems mission", "college mission", "what is the mission",
            "mission statement", "vision and mission", "vision mission", "philosophy",
            "key of success", "be and make",
        ),
    ),
    QAEntry(
        topic_id="why_choose_aiems",
        title="Institution Overview, Accreditation, Vision & Mission",
        source_file="about_aiems.txt",
        source_url="https://aiems.edu.in/aiems-advantages/",
        category="College Information",
        answer=(
            "Here are some key reasons students choose AIEMS:\n"
            "- Qualified faculty, modern labs, and a Koha-automated library with VTU e-consortium access.\n"
            "- 24x7 Wi-Fi campus with CCTV surveillance and a 500 Mbps dedicated internet line.\n"
            "- VTU-approved Research Centre (Amruta-Samshodhana) and the AIEMS-Toyota Centre of Excellence.\n"
            "- Only academic member of the Bidadi Industries Association, with strong industry MoUs and 82%+ placements.\n"
            "- Separate boys' and girls' hostels, hygienic canteen, and bus connectivity across Bengaluru with free shuttle service from Bidadi."
        ),
        questions=(
            "why choose aiems", "why aiems", "aiems advantages", "advantages",
            "highlights", "aiems highlights", "special features", "what is special about aiems",
            "pros of aiems", "is aiems good", "good college", "benefits of aiems",
            "key features", "salient features", "features of aiems", "y aiems", "why join aiems",
        ),
    ),

    # ── 2. COURSES, DEGREES & BRANCHES ─────────────────────────────────────────
    QAEntry(
        topic_id="all_courses",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/computer-science-and-engineering/",
        category="Academics",
        answer=(
            "AIEMS offers these programmes:\n"
            "- B.E. (4 years): CSE, AI & ML, ISE, ECE, Mechanical, and Civil Engineering.\n"
            "- Postgraduate (2 years): MBA (Marketing, HR, Finance, Business Analytics), M.Tech in CSE (AI & ML), and M.Tech in VLSI Design & Embedded Systems.\n"
            "- Diploma / Polytechnic (3 years): Civil, CSE, ECE, and Mechanical Engineering.\n"
            "- Research: Ph.D and M.Sc by Research in Computer Science, Civil, ECE, and Physics."
        ),
        questions=(
            "courses", "all courses", "courses offered", "what courses does aiems offer",
            "what courses are available", "programmes", "programs", "degrees", "departments",
            "all departments", "branches", "all branches", "wt r d curses", "crs", "curses",
            "corses", "streams", "what can i study", "subjects offered", "dept list",
            "branch list", "ug pg courses", "courses list", "list of courses",
            "available courses", "available branches", "aiems courses",
        ),
        forbidden_keywords=("fee", "fees", "hostel", "library", "bus", "placement"),
    ),
    QAEntry(
        topic_id="be_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/computer-science-and-engineering/",
        category="Academics",
        answer=(
            "AIEMS offers 4-year B.E. programmes affiliated to VTU and approved by AICTE (KCET code E168, COMEDK code E203):\n"
            "- Computer Science & Engineering (CSE) — 120 seats\n"
            "- Artificial Intelligence & Machine Learning (AIML) — 120 seats\n"
            "- Electronics & Communication Engineering (ECE) — 60 seats\n"
            "- Information Science & Engineering (ISE) — 60 seats\n"
            "- Mechanical Engineering (ME) — 30 seats\n"
            "- Civil Engineering (CE) — 30 seats\n"
            "The stated B.E. college fee is Rs 1,21,610. Admission is via KCET (45%), COMEDK (30%), or Management quota (25%)."
        ),
        questions=(
            "be", "b.e", "b.e.", "b.e details", "be details", "b e details", "b.e info",
            "be info", "btech", "b.tech", "b tech", "btech details", "btech info",
            "ug", "ug courses", "ug details", "ug info", "ug programs", "undergraduate",
            "undergraduate courses", "engineering details", "engineering courses",
            "engineering branches", "engineering info", "engg details", "engg courses",
            "be branches", "be courses", "be programs", "be programmes", "be intake",
            "b.e intake", "be seats", "be admission", "bachelor of engineering",
            "about be", "abt be", "tell me about be", "tell me about b.e",
            "be clg", "b.e. programmes", "all be branches", "be seat intake",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "mba", "mtech", "m.tech", "diploma", "polytechnic", "kcet code", "comedk code", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="cse_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/computer-science-and-engineering/",
        category="Academics",
        answer=(
            "Computer Science & Engineering (CSE) is a 4-year B.E. programme with an approved intake of 120 seats "
            "(also offered as a 3-year Diploma with 60 seats). The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "cse", "cse details", "cse info", "computer science", "computer science details",
            "cs", "cs details", "cs info", "about cse", "abt cse", "tell me about cse",
            "b.e cse", "be cse", "cse branch", "cse department", "cse course",
            "cse intake", "cse seats", "how many seats in cse", "intake of cse",
            "intake for cse", "approved intake cse", "cse seat count", "cse capacity",
            "computer science intake", "cs intake", "cs seats",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "mtech", "m.tech", "diploma", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="aiml_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/artificial-intelligence-and-machine-learning/",
        category="Academics",
        answer=(
            "Artificial Intelligence & Machine Learning (AIML / AM) is a 4-year B.E. programme with an approved intake of 120 seats. "
            "AIEMS also offers M.Tech in CSE (AI & ML) with 18 seats. The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "aiml", "ai&ml", "ai ml", "ai and ml", "am", "aiml details", "aiml info",
            "ai ml details", "about aiml", "abt aiml", "tell me about aiml",
            "artificial intelligence", "machine learning", "aiml branch", "aiml course",
            "aiml intake", "aiml seats", "how many seats in aiml", "intake of aiml",
            "intake for aiml", "am intake", "ai ml intake", "ai intake", "ai seats",
            "b.e aiml", "be aiml", "ai & ml",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "mtech", "m.tech", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="ise_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/information-science-and-engineering/",
        category="Academics",
        answer=(
            "Information Science & Engineering (ISE) is a 4-year B.E. programme with an approved intake of 60 seats. "
            "The department is headed by Dr. B.I.D. Kumar (Professor & HOD). The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "ise", "ise details", "ise info", "is", "information science",
            "information science details", "about ise", "abt ise", "tell me about ise",
            "ise branch", "ise course", "ise department", "ise intake", "ise seats",
            "how many seats in ise", "intake of ise", "intake for ise", "b.e ise", "be ise",
            "ise hod", "who is ise hod", "bid kumar",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="ece_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/electronics-communication-engineering/",
        category="Academics",
        answer=(
            "Electronics & Communication Engineering (ECE) is a 4-year B.E. programme with an approved intake of 60 seats "
            "(also offered as a 3-year Diploma with 60 seats). The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "ece", "ec", "e&c", "ece details", "ece info", "ec details",
            "electronics", "electronics and communication", "about ece", "abt ece",
            "tell me about ece", "ece branch", "ece course", "ece department",
            "ece intake", "ece seats", "how many seats in ece", "intake of ece",
            "intake for ece", "ec intake", "b.e ece", "be ece",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "diploma", "mtech", "m.tech", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="mech_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/mechanical-engineering/",
        category="Academics",
        answer=(
            "Mechanical Engineering (ME) is a 4-year B.E. programme with an approved intake of 30 seats "
            "(also offered as a 3-year Diploma with 60 seats). The department is headed by Dr. Rajeshwar Kadadevaramath. "
            "The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "mech", "me", "mechanical", "mechanical engineering", "mech details",
            "mech info", "me details", "about mech", "abt mech", "tell me about mechanical",
            "mech branch", "mech course", "mech department", "mech intake", "mech seats",
            "mechanical intake", "how many seats in mech", "intake of mech", "intake for mech",
            "me intake", "b.e mech", "be mech", "mech hod", "who is mech hod",
            "rajeshwar kadadevaramath",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "diploma", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="civil_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/civil-engineering/",
        category="Academics",
        answer=(
            "Civil Engineering (CE) is a 4-year B.E. programme with an approved intake of 30 seats "
            "(also offered as a 3-year Diploma with 60 seats). The department is headed by Dr. Akshata Anand Mulgund. "
            "The stated B.E. college fee is Rs 1,21,610."
        ),
        questions=(
            "civil", "ce", "civ", "civil engineering", "civil details", "civil info",
            "ce details", "about civil", "abt civil", "tell me about civil",
            "civil branch", "civil course", "civil department", "civil intake",
            "civil seats", "how many seats in civil", "intake of civil", "intake for civil",
            "ce intake", "b.e civil", "be civil", "civil hod", "who is civil hod",
            "akshata mulgund", "akshata anand mulgund",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "diploma", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="mba_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/mba/",
        category="Academics",
        answer=(
            "AIEMS offers a 2-year VTU-affiliated MBA programme with an approved intake of 60 seats "
            "(PGCET code B117, 50% PGCET quota, 50% Management quota; PGCET and KMAT accepted).\n"
            "Specialisations: Marketing Management, Human Resource Management, Financial Management, and Business Analytics.\n"
            "The stated MBA college fee is Rs 68,560."
        ),
        questions=(
            "mba", "mba details", "mba info", "about mba", "abt mba", "tell me about mba",
            "mba course", "mba program", "mba programme", "mba specialisations",
            "mba specializations", "mba branches", "mba intake", "mba seats",
            "how many seats in mba", "intake of mba", "mba admission", "how to join mba",
            "mba quota", "kmat", "marketing", "business analytics",
            "hr", "finance", "master of business administration", "mba duration",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "pgcet code", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria"),
    ),
    QAEntry(
        topic_id="pg_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/mba/",
        category="Academics",
        answer=(
            "AIEMS offers three postgraduate (PG) programmes (PGCET code B117, 50% PGCET quota):\n"
            "- MBA (2 years, 60 seats) — Marketing, HR, Financial Management, and Business Analytics. Stated fee: Rs 68,560.\n"
            "- M.Tech in CSE (AI & ML) — 18 seats.\n"
            "- M.Tech in VLSI Design & Embedded Systems — 18 seats."
        ),
        questions=(
            "pg", "pg courses", "pg programs", "pg programmes", "pg details",
            "pg info", "postgraduate", "postgraduate courses", "postgraduate programs",
            "post graduate", "masters", "masters courses", "about pg",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria"),
    ),
    QAEntry(
        topic_id="mtech_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/m-tech-vlsi-design-embedded-systems-ece/",
        category="Academics",
        answer=(
            "AIEMS offers two postgraduate M.Tech programmes (PGCET quota 50%, code B117):\n"
            "- M.Tech in CSE (AI & ML) — 18 seats\n"
            "- M.Tech in VLSI Design & Embedded Systems — 18 seats"
        ),
        questions=(
            "mtech", "m.tech", "m tech", "mtech details", "mtech info", "about mtech",
            "mtech courses", "mtech branches", "mtech intake", "mtech seats",
            "vlsi", "embedded systems", "vlsi design", "mtech aiml", "mtech cse",
            "m.tech vlsi", "m.tech aiml", "mt",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria"),
    ),
    QAEntry(
        topic_id="diploma_details",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/diploma-in-civil-engineering/",
        category="Academics",
        answer=(
            "AIEMS Polytechnic offers 3-year Diploma programmes approved by AICTE and DTE Karnataka, "
            "each with an approved intake of 60 seats: Civil, Computer Science & Engineering, "
            "Electronics & Communication, and Mechanical Engineering.\n"
            "For Diploma admissions, contact Principal Prof. Kari Ramakrishna at +91 9141201834 or aiemspolytechnic@gmail.com."
        ),
        questions=(
            "diploma", "polytechnic", "poly", "dip", "dplma", "diploma details",
            "diploma info", "polytechnic details", "polytechnic info", "about diploma",
            "about polytechnic", "diploma courses", "diploma branches", "diploma intake",
            "diploma seats", "diploma admission", "diploma contact", "diploma principal",
            "kari ramakrishna", "who is polytechnic principal", "diploma cse",
            "diploma civil", "diploma ece", "diploma mech", "diploma mechanical",
            "after 10th", "after sslc", "aiems polytechnic",
        ),
        forbidden_keywords=("fee", "fees", "cost", "tuition", "cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria"),
    ),
    QAEntry(
        topic_id="phd_research",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/about-aiems/",
        category="Academics",
        answer=(
            "AIEMS has a VTU-approved Research Centre called Amruta-Samshodhana offering "
            "Ph.D and M.Sc by Research in Computer Science, Civil Engineering, Electronics & Communication, and Physics. "
            "Duration is 3 years full-time or 6 years part-time."
        ),
        questions=(
            "phd", "ph.d", "ph d", "research", "research centre", "research center",
            "amruta samshodhana", "msc by research", "m.sc by research", "doctoral",
            "phd details", "phd courses", "phd duration", "research programmes",
            "research programs", "part time phd", "full time phd",
        ),
    ),
    QAEntry(
        topic_id="lateral_entry",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "Diploma holders can join directly into the 2nd year of B.E. through lateral entry. "
            "There are about 10% extra seats over the base intake in each of the six B.E. branches "
            "(confirm the latest seat count with admissions at +91 9036568150 / +91 9141201831)."
        ),
        questions=(
            "lateral entry", "lateral", "lat entry", "dcet", "diploma to be",
            "direct 2nd year", "second year admission", "after diploma",
            "lateral entry seats", "lateral entry intake", "diploma holders",
        ),
        forbidden_keywords=("eligibility", "eligible", "criteria"),
    ),
    QAEntry(
        topic_id="best_practices",
        title="Courses, Departments & Approved Intake",
        source_file="courses_and_departments.txt",
        source_url="https://aiems.edu.in/wp-content/uploads/2024/06/7.2.1.pdf",
        category="Academics",
        answer=(
            "AIEMS runs two key academic practices:\n"
            "- Evening Prep Classes (since 2021) for deeper subject interaction, mentorship, independent learning, and better exam results.\n"
            "- Project-Based Learning (since 2022) giving first-year students hands-on faculty-guided team projects in groups of 5 to 10."
        ),
        questions=(
            "best practices", "practices", "evening prep", "evening prep classes",
            "prep classes", "project based learning", "pbl", "epc", "teaching methods",
            "how do they teach", "academic practices",
        ),
    ),

    # ── 3. FEES, CODES, ADMISSIONS & SCHOLARSHIPS ──────────────────────────────
    QAEntry(
        topic_id="be_fee",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Fees & Admissions",
        answer=(
            "The B.E. college fee is Rs 1,21,610 (government fee rules apply by admission channel). "
            "For exact branch-wise or category-wise details, please confirm with admissions at +91 9036568150 / +91 9141201831."
        ),
        questions=(
            "be fee", "b.e fee", "b.e. fee", "b e fee", "be fees", "btech fee", "btech fees",
            "b.tech fee", "engineering fee", "engineering fees", "fee of engineering",
            "fees of engineering", "engg fee", "engg fees", "ug fee", "ug fees",
            "cse fee", "cse fees", "fee for cse", "fees for cse", "wt is the fee for cse",
            "ise fee", "ise fees", "fee for ise", "ece fee", "ece fees", "fee for ece",
            "aiml fee", "aiml fees", "fee for aiml", "ai ml fee", "mech fee", "mech fees",
            "fee for mech", "mechanical fee", "civil fee", "civil fees", "fee for civil",
            "be tuition", "btech fees kitna hai", "engineering cost", "college fee",
            "fees", "fee", "feez", "tuition fee", "tuition fees", "fee structure",
            "clg fee", "clg fees", "cost of studying",
        ),
        forbidden_keywords=("mba", "mtech", "m.tech", "diploma", "polytechnic", "hostel", "bus", "transport"),
    ),
    QAEntry(
        topic_id="mba_fee",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Fees & Admissions",
        answer=(
            "The MBA college fee is Rs 68,560 (government fee rules apply by admission channel). "
            "Please confirm current-year and category-wise fees with admissions at +91 9036568150 / +91 9141201831."
        ),
        questions=(
            "mba fee", "mba fees", "fee for mba", "fees for mba", "fee of mba",
            "mba cost", "mba tuition", "mba feez", "mba fee structure", "wt is mba fee",
            "how much is mba", "mba fees kitna hai",
        ),
    ),
    QAEntry(
        topic_id="diploma_mtech_fee",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Fees & Admissions",
        answer=(
            "The exact Diploma / Polytechnic or M.Tech fee amount isn't listed here. "
            "Please confirm directly with the admissions office at +91 9036568150 / +91 9141201831 "
            "(or +91 9141201834 / aiemspolytechnic@gmail.com for Polytechnic)."
        ),
        questions=(
            "diploma fee", "diploma fees", "fee for diploma", "polytechnic fee",
            "polytechnic fees", "mtech fee", "mtech fees", "m.tech fee", "fee for mtech",
            "vlsi fee", "phd fee", "poly fee", "dip fee",
        ),
    ),
    QAEntry(
        topic_id="entrance_codes",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "Here are the official AIEMS entrance codes:\n"
            "- KCET (B.E.): E168\n"
            "- COMEDK (B.E.): E203\n"
            "- PGCET (MBA / PG): B117"
        ),
        questions=(
            "codes", "entrance codes", "college code", "clg code", "cet code",
            "kcet code", "comedk code", "pgcet code", "mba code", "be code",
            "what is kcet code", "what is comedk code", "what is pgcet code",
            "aiems code", "aiems cet code", "e168", "e203", "b117", "117",
            "kcet", "comedk", "pgcet", "counselling code", "counseling code",
        ),
        forbidden_keywords=("cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    QAEntry(
        topic_id="admissions_process",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "2026-27 applications are open at https://aiems.in8.nopaperforms.com/.\n"
            "- B.E. seats: KCET (45%), COMEDK (30%), Management quota (25%).\n"
            "- MBA seats: KCET / PGCET (50%), Management quota (50%) — PGCET and KMAT accepted.\n"
            "For B.E./MBA admissions, call +91 9036568150 or +91 9141201831. "
            "For Diploma admissions, call +91 9141201834."
        ),
        questions=(
            "admission", "admissions", "admsn", "adm", "how to apply", "apply",
            "how to join", "how to get admission", "join aiems", "enroll", "enroll now",
            "apply online", "application form", "admission form", "admission process",
            "admission route", "seat matrix", "quota", "management quota", "kcet quota",
            "comedk quota", "2026 27 admission", "admissions open", "hw 2 join",
            "hw to apply", "admission details", "adm info", "entrance exams",
        ),
        forbidden_keywords=("cutoff", "cutoffs", "cut off", "rank", "ranks", "closing", "eligibility", "eligible", "criteria", "options", "2 lakh", "200000"),
    ),
    # ── 3B. ELIGIBILITY, CUTOFF RANKS & OPTIONS ────────────────────────────────
    QAEntry(
        topic_id="be_eligibility",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "For B.E. admission (including CSE, AI & ML, ISE, ECE, Mechanical, and Civil):\n"
            "- Pass 2nd PUC / Class 12 with English, plus Physics and Mathematics as compulsory subjects and one optional subject (Chemistry, Computer Science, Electronics, Bio-Tech, or Biology).\n"
            "- Minimum 45% aggregate in optional subjects for General category (40% for Karnataka SC, ST, and OBC categories).\n"
            "- Seats are filled via KCET (45%, code E168), COMEDK UGET (30%, code E203), or Management Quota (25%)."
        ),
        questions=(
            "eligibility", "eligibility criteria", "what is the eligibility", "how about the eligibility",
            "hw about eligibility", "be eligibility", "b.e eligibility", "btech eligibility",
            "ug eligibility", "engineering eligibility", "engg eligibility", "cse eligibility",
            "cs eligibility", "aiml eligibility", "ise eligibility", "ece eligibility",
            "mech eligibility", "civil eligibility", "admission eligibility", "am i eligible",
            "who can apply", "qualification required", "criteria", "minimum marks",
            "percentage required", "12th marks required", "puc marks", "elig", "eligib",
        ),
        forbidden_keywords=("mba", "mtech", "m.tech", "diploma", "polytechnic", "lateral", "dcet", "cutoff", "cut off", "rank"),
    ),
    QAEntry(
        topic_id="mba_eligibility",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "For MBA admission, you need a recognized Bachelor's degree (10+2+3 or 10+2+4) in any discipline "
            "with at least 50% aggregate marks (45% for reserved categories). Final-year students can apply provisionally.\n"
            "AIEMS accepts Karnataka PGCET (code B117), KMAT, or CMAT, plus Management Quota (50% PGCET / 50% Management)."
        ),
        questions=(
            "mba eligibility", "mba criteria", "mba qualification", "mba minimum marks",
            "who can apply for mba", "eligible for mba", "mba percentage", "mba elig",
        ),
    ),
    QAEntry(
        topic_id="mtech_eligibility",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "For M.Tech (CSE AI & ML, or VLSI Design & Embedded Systems), you need a relevant B.E. / B.Tech degree "
            "from a recognized university meeting VTU and AICTE minimum marks/CGPA criteria. "
            "Admissions go through Karnataka PGCET or GATE."
        ),
        questions=(
            "mtech eligibility", "m.tech eligibility", "mtech criteria", "eligible for mtech",
            "vlsi eligibility", "mtech qualification", "pg eligibility", "mtech elig",
        ),
    ),
    QAEntry(
        topic_id="diploma_eligibility",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "For 3-year Diploma / Polytechnic courses (Civil, CSE, ECE, Mechanical), you need to pass "
            "SSLC / Class 10 or equivalent from a recognized board. Call +91 9141201834 for Polytechnic admissions."
        ),
        questions=(
            "diploma eligibility", "polytechnic eligibility", "poly eligibility", "dip eligibility",
            "diploma criteria", "eligible for diploma", "10th marks for diploma", "sslc eligibility",
        ),
    ),
    QAEntry(
        topic_id="lateral_eligibility",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "For B.E. Lateral Entry (direct 2nd year / 3rd semester), you need either a 3-year Engineering Diploma "
            "(DTE/VTU approved) or a B.Sc. degree with Mathematics at graduation level, admitted through DCET or management quota."
        ),
        questions=(
            "lateral entry eligibility", "lateral eligibility", "dcet eligibility",
            "direct second year eligibility", "diploma to be eligibility", "eligible for dcet",
        ),
    ),
    QAEntry(
        topic_id="cse_cutoff",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://cetonline.karnataka.gov.in/kea/",
        category="Admissions",
        answer=(
            "Here are the published General Merit (GM) closing ranks for B.E. Computer Science & Engineering (CSE) at AIEMS "
            "(compiled from KEA/COMEDK counselling trackers — confirm final figures on cetonline.karnataka.gov.in):\n"
            "- KCET 2025 (code E168): ~71,980 (Round 1), ~1,03,159 (Round 2), ~2,28,555 (Final / Round 3).\n"
            "- KCET 2026 (provisional up to Round 2): ~1,46,117.\n"
            "- KCET 2024 Round 1 reference: ~83,253.\n"
            "- COMEDK (code E203): ~1,10,891 (2025 final) | ~88,961 R1 to ~1,00,080 final (2024).\n"
            "If your rank is around 2,00,000, CSE was within reach in KCET 2025's final round, though it closed earlier in Round 1/2. "
            "Other strong options include AI & ML, ISE, ECE, Mechanical, Civil, waiting for extended rounds, COMEDK, or Management Quota."
        ),
        questions=(
            "cse cutoff", "cs cutoff", "cse cut off", "cs cut off", "cse kcet cutoff",
            "cs kcet cutoff", "cse rank", "cs rank", "what was the cutoff rank for cs",
            "what was the cut off rank for cs last year", "cutoff for cse", "cutoff for cs",
            "cse closing rank", "computer science cutoff", "computer science rank",
            "last year cse cutoff", "last year cs cutoff", "cs cutoff 2025", "cse cutoff 2025",
            "cse cutoff 2026", "cs cutoff 2026", "be cse cutoff", "cse cutoff and other options",
            "cut off rank for cs", "cutoff rank for cse",
            "what was the cut off rank for cs last year and what are my other options",
            "what was the cutoff rank for cs last year and what are my other options",
            "cs cutoff and other options",
        ),
        forbidden_keywords=("comedk", "mba", "pgcet"),
    ),
    QAEntry(
        topic_id="kcet_cutoff_all",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://cetonline.karnataka.gov.in/kea/",
        category="Admissions",
        answer=(
            "Here are the published KCET General Merit (GM) closing ranks for AIEMS (KEA code E168, from KEA trackers like Shiksha/KeyExamDates/EdCore):\n"
            "- KCET 2025: CSE ~2,28,555 (R1 ~71,980 | R2 ~1,03,159), AI & ML ~2,60,927 (R1 ~60,921), ISE ~2,13,400 (R1 ~84,404), ECE ~2,41,429 (R1 ~83,009), Mechanical ~1,44,054 (R1), Civil ~1,41,360 (R1).\n"
            "- KCET 2026 (provisional up to R2): AI & ML ~1,29,645, CSE ~1,46,117, ECE ~1,81,665, Mechanical ~2,58,028, Civil ~2,73,184.\n"
            "Reserved categories (2A, 2B, 3A, 3B, SC, ST, Rural/HK) vary by round — verify exact lists on cetonline.karnataka.gov.in."
        ),
        questions=(
            "kcet cutoff", "kcet cut off", "cutoff", "cut off", "cutoffs", "cutoff rank",
            "rank required", "closing rank", "be cutoff", "b.e cutoff", "engineering cutoff",
            "aiems cutoff", "aiems kcet cutoff", "all branch cutoff", "cutoff 2025",
            "cutoff 2026", "last year cutoff", "kcet rank", "cet cutoff", "cet rank",
            "aiml cutoff", "ise cutoff", "ece cutoff", "mech cutoff", "civil cutoff",
            "aiml rank", "ise rank", "ece rank", "mech rank", "civil rank",
        ),
        forbidden_keywords=("comedk", "mba", "pgcet", "2 lakh", "200000", "2,00,000", "other options"),
    ),
    QAEntry(
        topic_id="comedk_cutoff",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://www.comedk.org/",
        category="Admissions",
        answer=(
            "Published COMEDK 2025 General Merit closing ranks for AIEMS (code E203, from Careers360/Collegedunia):\n"
            "- CSE: ~1,10,891 (2024: ~88,961 R1 to ~1,00,080 final)\n"
            "- ECE: ~1,03,927 | Mechanical: ~87,491 | AI & ML: ~81,494 | Civil: ~81,346 (trend) | ISE: ~74,414.\n"
            "Check official round-wise PDFs at https://www.comedk.org/."
        ),
        questions=(
            "comedk cutoff", "comedk cut off", "comedk rank", "comedk cse cutoff",
            "comedk closing rank", "comedk 2025 cutoff", "comedk 2024 cutoff",
        ),
    ),
    QAEntry(
        topic_id="pgcet_mba_cutoff",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://cetonline.karnataka.gov.in/kea/",
        category="Admissions",
        answer=(
            "For MBA at AIEMS (PGCET code B117), published General Merit closing ranks were around "
            "22,449 (2024) and 27,471 (2025 Round 1). Reserved category ranks typically ranged from "
            "about 24,300 to 31,800+ depending on category and round."
        ),
        questions=(
            "mba cutoff", "mba cut off", "pgcet cutoff", "pgcet cut off", "mba rank",
            "pgcet rank", "mba closing rank", "b117 cutoff",
        ),
    ),
    QAEntry(
        topic_id="rank_2_lakh_options",
        title="Eligibility Criteria, KCET/COMEDK/PGCET Cutoffs & Rank Options",
        source_file="cutoffs_and_eligibility.txt",
        source_url="https://aiems.edu.in/admissions/",
        category="Admissions",
        answer=(
            "With a KCET rank around 2,00,000, here is how AIEMS (code E168, GM) compares:\n"
            "- In KCET 2025's final round, CSE (~2,28,555), AI & ML (~2,60,927), ISE (~2,13,400), and ECE (~2,41,429) all closed past 2,00,000.\n"
            "- In KCET 2026 provisional R1/R2 data, CSE closed earlier (~1,46,117), AI & ML (~1,29,645), and ECE (~1,81,665), while Mechanical (~2,58,028) and Civil (~2,73,184) stayed open past 2,00,000.\n"
            "Your other options if CSE closes before your rank:\n"
            "- Wait for Round 2 or Extended Round (Round 3), when cutoffs widen sharply.\n"
            "- Keep AI & ML, ISE, ECE, Mechanical, and Civil in your KEA option entry.\n"
            "- Check reserved/Rural/HK categories, COMEDK (code E203), Management Quota (call +91 9036568150 / +91 9141201831), or Diploma + DCET lateral entry."
        ),
        questions=(
            "2 lakh rank", "2,00,000 rank", "200000 rank", "my rank is 2 lakh",
            "what are my other options", "other options", "if i dont get cse",
            "if i don't get cse", "options if kcet rank is 2 lakh", "branches for 2 lakh rank",
            "can i get cse with 2 lakh rank", "can i get aiems with 2 lakh rank",
            "alternatives if rank is low", "what if cutoff is 2 lakh", "cutoff 2 lakh options",
            "rank 2 lakh other options", "what else can i join",
            "what are my other options for a 2 lakh rank", "options for 2 lakh rank",
            "2 lakh rank options", "200000 rank options", "2,00,000 rank options",
            "if my rank is 2 lakh", "what are my options if rank is 2 lakh",
        ),
    ),
    QAEntry(
        topic_id="scholarships",
        title="Admissions, Entrance Codes, Fee Structure & Scholarships",
        source_file="admissions_and_scholarships.txt",
        source_url="https://aiems.edu.in/scholarships/",
        category="Scholarships",
        answer=(
            "AIEMS supports students through:\n"
            "- Karnataka State Scholarship Portal (SSP) for SC, ST, and OBC students (generally open Feb–June; e.g. income below Rs 2.5 lakh for SC — confirm limits on the SSP portal).\n"
            "- National Scholarships Portal (NSP): https://scholarships.gov.in/\n"
            "- Management and merit scholarships offered by the college."
        ),
        questions=(
            "scholarship", "scholarships", "schlr", "schlrshp", "skolarship",
            "financial aid", "ssp", "nsp", "karnataka scholarship", "sc st scholarship",
            "obc scholarship", "merit scholarship", "fee waiver", "concession",
            "income limit", "ssp portal", "nsp portal", "loan", "scholarship details",
            "is scholarship available", "how to apply for scholarship",
        ),
    ),

    # ── 4. HOSTEL & CAMPUS FACILITIES ──────────────────────────────────────────
    QAEntry(
        topic_id="hostel_overview",
        title="Hostel Rules, Facilities & Amenities",
        source_file="hostel_and_facilities.txt",
        source_url="https://aiems.edu.in/hostel/",
        category="Hostel",
        answer=(
            "Yes, AIEMS has separate on-campus boys' and girls' hostels with 24/7 security:\n"
            "- Capacity: about 93 students (girls) and 110 students (boys).\n"
            "- Rooms: 3-sharing or 5-sharing with attached bathrooms and lift facility.\n"
            "- Furnishings: single bed, study table, wardrobe, book rack, lighting, electrical and computer points.\n"
            "- Also includes a common study area, indoor play area, and caretaker room on each floor."
        ),
        questions=(
            "hostel", "hstl", "hostl", "hostel details", "hostel info", "hostel facilities",
            "is hostel available", "does aiems have hostel", "hostel rooms", "room sharing",
            "3 sharing", "5 sharing", "hostel capacity", "how many students in hostel",
            "attached bathroom", "lift", "sahajeevana", "accommodation", "dorm", "stay",
            "where is hostel", "whr is hstl", "hostel overview", "about hostel",
        ),
        forbidden_keywords=("girl", "girls", "women", "female", "boy", "boys", "men", "male", "rules", "curfew", "don't", "dont", "ragging"),
    ),
    QAEntry(
        topic_id="girls_hostel_rules",
        title="Hostel Rules, Facilities & Amenities",
        source_file="hostel_and_facilities.txt",
        source_url="https://aiems.edu.in/hostel/",
        category="Hostel",
        answer=(
            "Here are the key girls' hostel rules:\n"
            "- Main gate is open 6:30 am to 7:00 pm; residents must be inside by 7:00 pm and sign the register.\n"
            "- Night-in register is at 9:30 pm; studying in library/labs after 7:00 pm needs written permission.\n"
            "- Late coming requires a written explanation; more than three unauthorised late arrivals in a semester are reported to guardians.\n"
            "- No outsiders after 7:00 pm and no male visitors allowed."
        ),
        questions=(
            "girls hostel", "girls hostel rules", "ladies hostel", "women hostel",
            "female hostel", "gh rules", "girls curfew", "girls gate timing",
            "girls hostel timings", "girls hostel closing time", "girls return time",
            "girls hostel capacity", "female hostel rules", "night in girls",
        ),
    ),
    QAEntry(
        topic_id="boys_hostel_rules",
        title="Hostel Rules, Facilities & Amenities",
        source_file="hostel_and_facilities.txt",
        source_url="https://aiems.edu.in/hostel/",
        category="Hostel",
        answer=(
            "Here are the key boys' hostel rules:\n"
            "- Main gate is open 6:30 am to 9:00 pm; return before 9:00 pm.\n"
            "- Dinner is served from 8:00 pm to 8:30 pm in the canteen.\n"
            "- Night-in register is at 9:30 pm (11:30 pm for those studying at college).\n"
            "- More than three unauthorised late arrivals in a semester are reported to guardians, and no girls are allowed inside."
        ),
        questions=(
            "boys hostel", "boys hostel rules", "gents hostel", "men hostel",
            "male hostel", "bh rules", "boys curfew", "boys gate timing",
            "boys hostel timings", "boys hostel closing time", "boys dinner timing",
            "dinner time", "boys return time", "boys hostel capacity",
        ),
    ),
    QAEntry(
        topic_id="hostel_dos_donts",
        title="Hostel Rules, Facilities & Amenities",
        source_file="hostel_and_facilities.txt",
        source_url="https://aiems.edu.in/hostel/",
        category="Hostel",
        answer=(
            "General rules for both hostels:\n"
            "- Follow the Chief Warden, attend classes regularly, keep rooms clean, and use your own lock.\n"
            "- No cooking, electric stoves, immersion coils, smoking, tobacco, liquor, or drugs.\n"
            "- Don't add extra electrical fittings or change allotted rooms/furniture without permission.\n"
            "- Ragging is strictly banned and can lead to expulsion; property damage costs are recovered from students."
        ),
        questions=(
            "hostel rules", "hostel dos and donts", "dos and donts", "do's and don'ts",
            "ragging", "anti ragging", "is cooking allowed", "can we cook in hostel",
            "electric stove", "immersion coil", "chief warden", "warden", "alcohol",
            "smoking", "hostel regulations", "hostel discipline",
        ),
    ),
    QAEntry(
        topic_id="other_facilities",
        title="Hostel Rules, Facilities & Amenities",
        source_file="hostel_and_facilities.txt",
        source_url="https://aiems.edu.in/canteen/",
        category="Facilities",
        answer=(
            "Campus facilities include a spacious hygienic canteen, 24x7 Wi-Fi with a 500 Mbps "
            "dedicated internet line, CCTV surveillance, department labs, indoor and outdoor sports, "
            "and support provisions for physically challenged students."
        ),
        questions=(
            "facilities", "campus facilities", "other facilities", "amenities",
            "canteen", "food", "cafeteria", "mess", "wifi", "wi-fi", "internet",
            "internet speed", "500 mbps", "cctv", "labs", "laboratories", "sports",
            "games", "physically challenged", "disability aid", "infrastructure",
            "fclties", "cantn", "sprts", "gym",
        ),
    ),

    # ── 5. LIBRARY ─────────────────────────────────────────────────────────────
    QAEntry(
        topic_id="library_timings",
        title="Central Library, Timings, Collection & E-Resources",
        source_file="library.txt",
        source_url="https://aiems.edu.in/library/",
        category="Library",
        answer="The central library is open Monday to Saturday, from 9:00 am to 7:00 pm.",
        questions=(
            "library timings", "library timing", "library time", "library hours",
            "when does library open", "when does library close", "lib timing",
            "lib timings", "lib time", "lib hours", "is library open on saturday",
            "is library open on sunday", "library open", "library close",
        ),
    ),
    QAEntry(
        topic_id="librarian",
        title="Central Library, Timings, Collection & E-Resources",
        source_file="library.txt",
        source_url="https://aiems.edu.in/library/",
        category="Library",
        answer=(
            "The librarian is Mr. Sangayya S Hiremath. You can reach him at "
            "+91 9986676800, +91 7676922581, or librarian@aiems.edu.in."
        ),
        questions=(
            "librarian", "who is the librarian", "librarian name", "librarian contact",
            "librarian phone", "librarian email", "library contact", "library phone",
            "library email", "sangayya", "sangayya hiremath", "lib contact",
        ),
    ),
    QAEntry(
        topic_id="library_details",
        title="Central Library, Timings, Collection & E-Resources",
        source_file="library.txt",
        source_url="https://aiems.edu.in/library/",
        category="Library",
        answer=(
            "The AIEMS central library runs on Koha software with barcoded ID cards and an "
            "in-campus OPAC catalogue (open Monday to Saturday, 9:00 am to 7:00 pm).\n"
            "- Collection: 3,520 titles, 22,746 volumes, 14 print journals, 5 magazines, 1,081 CDs/DVDs, 200 student projects, 10 newspapers, VTU question papers (since 2018), and an SC/ST Book Bank.\n"
            "- E-resources: about 12,499 e-journals, 1,800 conference proceedings (IEEE, Springer, ScienceDirect, etc.), 44,134 e-books, plus NDLI and SWAYAM-NPTEL."
        ),
        questions=(
            "library", "lib", "libry", "library details", "library info", "about library",
            "library books", "how many books", "collection", "volumes", "titles",
            "koha", "opac", "ebooks", "e-books", "ejournals", "e-journals", "e-resources",
            "digital library", "ndli", "nptel", "swayam", "question papers", "book bank",
            "sc st book bank", "magazines", "newspapers", "ieee", "springer",
        ),
    ),

    # ── 6. TRANSPORTATION ──────────────────────────────────────────────────────
    QAEntry(
        topic_id="transportation",
        title="Transportation, Bus Routes & Campus Shuttle",
        source_file="transportation.txt",
        source_url="https://aiems.edu.in/transportation/",
        category="Transportation",
        answer=(
            "AIEMS runs buses on eight routes covering up to about 50 km, including Ramanagara, "
            "Channapatna, JP Nagar, Jayanagar, Kanakapura, Jalahalli, Sunkadakatte, Banashankari, "
            "Vijayanagar, Basaveshwaranagar, Rajajinagar, Kengeri, and Rajarajeshwari Nagar.\n"
            "There is also a regular shuttle from Bidadi Cross (free from Bidadi to the college), "
            "and charges vary by distance and stop."
        ),
        questions=(
            "transport", "transportation", "trnsprt", "bus", "buses", "buss",
            "bus routes", "bus route", "bus facility", "bus details", "college bus",
            "clg bus", "shuttle", "bidadi shuttle", "free shuttle", "bus fees",
            "bus charges", "does bus come to", "jp nagar", "jayanagar", "kengeri",
            "banashankari", "rajajinagar", "vijayanagar", "ramanagara", "channapatna",
            "kanakapura", "jalahalli", "rr nagar", "sunkadakatte", "commute", "how to reach",
            "bmtc", "ksrtc", "train",
        ),
    ),

    # ── 7. TRAINING & PLACEMENTS ───────────────────────────────────────────────
    QAEntry(
        topic_id="placements_overview",
        title="Training, Placements, Skill Programmes & Recruiters",
        source_file="placements.txt",
        source_url="https://aiems.edu.in/training-placements/",
        category="Placements",
        answer=(
            "AIEMS reports more than 82% placements, supported by strong industry collaborations "
            "(27+ MoUs on the home page) and memberships in BITES, BIA (Bidadi Industries Association), "
            "AICTE Internshala, and VTU CPC. Most placed offers fall around Rs 2.4 to 4.0 LPA, with "
            "top MBA offers reaching Rs 13–13.36 LPA (Jaro Education) and Rs 7.3–7.5 LPA in B.E. CSE "
            "(TCS, Manhattan Associates)."
        ),
        questions=(
            "placements", "placement", "plcmnt", "plcmnts", "tell me about placements",
            "placement details", "placement info", "placement stats", "placement percentage",
            "placement rate", "how are placements", "are placements good", "t&p", "tpo",
            "training and placements", "placement cell", "mous", "mou", "coe",
            "toyota coe", "bia", "bites", "vtu cpc", "saturday iii",
        ),
        forbidden_keywords=("director", "john bruno", "email", "recruiters", "companies", "package", "salary", "lpa", "skill", "path2math"),
    ),
    QAEntry(
        topic_id="placement_director",
        title="Training, Placements, Skill Programmes & Recruiters",
        source_file="placements.txt",
        source_url="https://aiems.edu.in/training-placements/",
        category="Placements",
        answer="The Director of Training & Placements is Prof. John Bruno. You can email the placement cell at aiemstpo@gmail.com.",
        questions=(
            "placement director", "who is director of placements", "director of placements",
            "tpo head", "tpo email", "tpo contact", "placement contact", "placement email",
            "john bruno", "prof john bruno", "who handles placements", "placement head",
            "aiemstpo",
        ),
    ),
    QAEntry(
        topic_id="placement_packages",
        title="Training, Placements, Skill Programmes & Recruiters",
        source_file="placements.txt",
        source_url="https://aiems.edu.in/training-placements/",
        category="Placements",
        answer=(
            "Reported offers typically range around Rs 2.4 to 4.0 LPA for most roles, "
            "with MBA offers listed at Rs 4–6 LPA (Pursuit Future Technologies) and up to Rs 13.36 LPA (Jaro Education). "
            "Highlighted B.E. CSE alumni offers include Rs 7.50 LPA (Manhattan Associates) and Rs 7.30 LPA (TCS)."
        ),
        questions=(
            "package", "packages", "pkg", "avg package", "average package", "highest package",
            "max package", "salary", "sal", "ctc", "lpa", "how much salary", "placement package",
            "top package", "pallavi mahesh", "rishi chowdari", "bhavana patil",
        ),
    ),
    QAEntry(
        topic_id="recruiters",
        title="Training, Placements, Skill Programmes & Recruiters",
        source_file="placements.txt",
        source_url="https://aiems.edu.in/training-placements/",
        category="Placements",
        answer=(
            "Recruiters in 2025 drives include TCS, Infosys, Accenture, Capgemini, BEL, "
            "TVS Electronics, Cognizant, Zoho, Vodafone Services, IndiaMART, Lenskart, Asian Paints, "
            "and Quess Corp. Earlier drives (2022–2024) included Wipro, HCL, IBM, Tech Mahindra, "
            "Virtusa, Genpact, L&T, Akamai, Engineers India Limited, and Shree Cement."
        ),
        questions=(
            "recruiters", "companies", "top recruiters", "which companies visit",
            "2025 recruiters", "earlier recruiters", "companies visiting", "hiring companies",
            "does tcs visit", "does infosys visit", "comps", "cmpnies", "who recruits",
            "job companies", "placement companies", "mncs",
        ),
    ),
    QAEntry(
        topic_id="skill_programmes",
        title="Training, Placements, Skill Programmes & Recruiters",
        source_file="placements.txt",
        source_url="https://aiems.edu.in/training-placements/",
        category="Placements",
        answer=(
            "AIEMS offers employability training including Path2Math, Zero to Java, verbal and "
            "technical aptitude (Seventh Sense), ACE – Essentials of English, branch-specific "
            "training for ECE/Mechanical/Civil, GATE/UPSC/KPSC/AFCAT seminars, study abroad guidance, "
            "and collaborations with Q Spiders, ATAS, Yuvamytr EdTech, and EGC LLP."
        ),
        questions=(
            "skill programmes", "skill programs", "training", "placement training",
            "path2math", "zero to java", "seventh sense", "ace english", "q spiders",
            "gate prep", "upsc prep", "soft skills", "aptitude", "mock interviews",
            "internship training", "study abroad", "psychometric",
        ),
    ),

    # ── 8. PEOPLE, LOCATION, CONTACT & USEFUL LINKS ────────────────────────────
    QAEntry(
        topic_id="principal",
        title="Contacts, Quality Disclosures, Social Links & Data Notes",
        source_file="location_and_contact.txt",
        source_url="https://aiems.edu.in/principals-message/",
        category="Contact",
        answer=(
            "The Principal for B.E. and MBA is Dr. Santosh M Muranal (+91 9036568150, +91 9141201831, principal@aiems.edu.in).\n"
            "The Principal of AIEMS Polytechnic (Diploma) is Prof. Kari Ramakrishna (+91 9141201834, aiemspolytechnic@gmail.com)."
        ),
        questions=(
            "principal", "who is the principal", "princi", "prncpl", "principal name",
            "principal contact", "principal phone", "principal email", "santosh muranal",
            "dr santosh muranal", "principal of aiems", "college principal", "clg principal",
        ),
    ),
    QAEntry(
        topic_id="hods",
        title="Contacts, Quality Disclosures, Social Links & Data Notes",
        source_file="location_and_contact.txt",
        source_url="https://aiems.edu.in/contact/",
        category="Contact",
        answer=(
            "Department heads listed in official disclosures include:\n"
            "- ISE: Dr. B.I.D. Kumar (Professor & HOD)\n"
            "- Mechanical Engineering: Dr. Rajeshwar Kadadevaramath (HOD)\n"
            "- Civil Engineering: Dr. Akshata Anand Mulgund (Associate Professor & HOD)"
        ),
        questions=(
            "hod", "hods", "who are the hods", "department heads", "head of department",
            "faculty heads", "list of hods", "all hods",
        ),
    ),
    QAEntry(
        topic_id="location_address",
        title="Contacts, Quality Disclosures, Social Links & Data Notes",
        source_file="location_and_contact.txt",
        source_url="https://aiems.edu.in/contact/",
        category="Contact",
        answer=(
            "AIEMS is located at Bidadi Industrial Town, Ramanagaram, near Toyota Kirloskar Motors Road, "
            "Bengaluru, Karnataka – 562109."
        ),
        questions=(
            "location", "where is aiems", "where is aiems located", "address",
            "aiems address", "college address", "clg address", "loc", "addr", "pin code",
            "pincode", "562109", "bidadi", "where is the college", "whr is aiems",
            "kaha hai", "direction", "map", "google map", "area",
        ),
    ),
    QAEntry(
        topic_id="contact_details",
        title="Contacts, Quality Disclosures, Social Links & Data Notes",
        source_file="location_and_contact.txt",
        source_url="https://aiems.edu.in/contact/",
        category="Contact",
        answer=(
            "Here are the official AIEMS contacts:\n"
            "- General / B.E. & MBA: +91 9036568150, +91 9141201831 | principal@aiems.edu.in\n"
            "- Diploma / Polytechnic: +91 9141201834 | aiemspolytechnic@gmail.com\n"
            "- Training & Placements: aiemstpo@gmail.com\n"
            "- Library: +91 9986676800, +91 7676922581 | librarian@aiems.edu.in"
        ),
        questions=(
            "contact", "contact details", "contact info", "cntct", "phone", "phone number",
            "number", "phn", "mob", "mobile number", "call", "email", "email id", "eml",
            "mail", "office number", "admission contact", "admissions contact",
            "how to contact", "contact aiems", "helpline", "enquiry number",
        ),
    ),
    QAEntry(
        topic_id="social_and_links",
        title="Contacts, Quality Disclosures, Social Links & Data Notes",
        source_file="location_and_contact.txt",
        source_url="https://aiems.edu.in/useful-links/",
        category="Useful Links",
        answer=(
            "You can follow AIEMS on Instagram (@aiems_bengaluru), X (@AmrutaBidadi), and Facebook. "
            "Other useful official links include the Academic Calendar, AMRUTA VAANi newsletter, "
            "VTU Academic Calendar (https://vtu.ac.in/en/academic-calendar/), VTU Syllabus "
            "(https://vtu.ac.in/en/b-e-scheme-syllabus/), and the Student ERP Login."
        ),
        questions=(
            "social media", "instagram", "insta", "ig", "facebook", "fb", "twitter", "x",
            "calendar", "academic calendar", "event calendar", "syllabus", "vtu syllabus",
            "newsletter", "amruta vaani", "erp", "erp login", "portal", "gallery",
            "useful links", "website", "official website", "grievance", "feedback",
            "mandatory disclosure", "alumni", "careers",
        ),
    ),
)

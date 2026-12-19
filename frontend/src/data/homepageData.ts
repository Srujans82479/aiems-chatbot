import type {
  BestPractice,
  DiscoverCard,
  HeroSlide,
  MegaMenuGroup,
  NavLinkItem,
  NewsItem,
} from '@/types';

export const SITE_INFO = {
  name: 'Amruta Institute of Engineering and Management Sciences',
  shortName: 'AIEMS',
  trustName: 'BVV Sangha',
  email: 'principal@aiems.edu.in',
  phones: '+91 9036568150, +91 9141201831',
  footerPhone: '+91 9141201831',
  addressLines: [
    'Bidadi Industrial Town,',
    'Ramanagaram,',
    'Near Toyota Kirloskar Motors Road,',
    'Bengaluru, Karnataka-562109',
  ],
  officialUrl: 'https://aiems.edu.in/',
  admissionPortalUrl: 'https://aiems.in8.nopaperforms.com/',
  enrollUrl: 'https://aiems.edu.in/admission',
  profileUrl: 'https://aiems.edu.in/lp-profile/',
  videoTourUrl: 'https://www.easytourz.com/BT-EmabedTour/SEID19debe4236af/7ee788745a182523',
  bestPracticesPdf: 'https://aiems.edu.in/wp-content/uploads/2024/06/7.2.1.pdf',
  social: {
    facebook: 'https://www.facebook.com/share/1GbZTCokWT/',
    twitter: 'https://x.com/i/flow/login?redirect_after_login=%2FAmrutaBidadi',
    instagram: 'https://www.instagram.com/aiems_bengaluru?igsh=a3FsZW43bXIxY3d0',
  },
} as const;

export const TOP_UTILITY_LINKS: NavLinkItem[] = [
  { label: 'Life at AIEMS', href: 'https://aiems.edu.in/university-life/' },
  { label: 'Alumni', href: 'https://aiems.edu.in/alumni/' },
  { label: 'Contact Us', href: 'https://aiems.edu.in/contact/' },
  { label: 'NIRF', href: 'https://aiems.edu.in/nirf/' },
  { label: 'ERP Login', href: 'https://aiems.edu.in/erp-login/' },
];

export const DEPARTMENTS_MEGA_MENU: {
  undergraduate: MegaMenuGroup;
  postgraduate: MegaMenuGroup;
  polytechnic: MegaMenuGroup;
  other: MegaMenuGroup;
  blurb: string;
} = {
  undergraduate: {
    heading: 'Undergraduate',
    items: [
      {
        label: 'Artificial Intelligence & Machine Learning',
        href: 'https://aiems.edu.in/artificial-intelligence-and-machine-learning/',
        icon: 'bot',
      },
      {
        label: 'Civil Engineering',
        href: 'https://aiems.edu.in/civil-engineering/',
        icon: 'building',
      },
      {
        label: 'Computer Science and Engineering',
        href: 'https://aiems.edu.in/computer-science-and-engineering/',
        icon: 'monitor',
      },
      {
        label: 'Electronics & Communication',
        href: 'https://aiems.edu.in/electronics-communication-engineering/',
        icon: 'cpu',
      },
      {
        label: 'Information Science and Engineering',
        href: 'https://aiems.edu.in/information-science-and-engineering/',
        icon: 'database',
      },
      {
        label: 'Mechanical Engineering',
        href: 'https://aiems.edu.in/mechanical-engineering/',
        icon: 'cog',
      },
    ],
  },
  postgraduate: {
    heading: 'Postgraduate Program',
    items: [
      {
        label: 'Master of Business Administration',
        href: 'https://aiems.edu.in/mba/',
        icon: 'briefcase',
      },
      {
        label: 'M.Tech-VLSI DESIGN & EMBEDDED SYSTEMS',
        href: 'https://aiems.edu.in/m-tech-vlsi-design-embedded-systems-ece/',
        icon: 'chip',
      },
      {
        label: 'M.Tech-ARTIFICIAL INTELLIGENCE & MACHINE LEARNING',
        href: 'https://aiems.edu.in/m-tech-vlsi-design-embedded-systems-ece-2/',
        icon: 'brain',
      },
    ],
  },
  polytechnic: {
    heading: 'Polytechnic',
    items: [
      {
        label: 'Diploma in Civil Engineering',
        href: 'https://aiems.edu.in/diploma-in-civil-engineering/',
        icon: 'building',
      },
      {
        label: 'Diploma in Computer Science',
        href: 'https://aiems.edu.in/diploma-in-computer-science/',
        icon: 'monitor',
      },
      {
        label: 'Diploma in E & C',
        href: 'https://aiems.edu.in/diploma-in-electronics-and-communication/',
        icon: 'zap',
      },
      {
        label: 'Diploma in Mechanical Engineering',
        href: 'https://aiems.edu.in/diploma-in-mechanical-engineering/',
        icon: 'wrench',
      },
    ],
  },
  other: {
    heading: 'Other Department',
    items: [
      {
        label: 'Department of Basic Science',
        href: 'https://aiems.edu.in/department-of-basic-science/',
        icon: 'flask',
      },
      {
        label: 'Admin Department',
        href: 'https://aiems.edu.in/admin-staff/',
        icon: 'users',
      },
    ],
  },
  blurb:
    'Towering presence in Academics: Over 160 academic institutions comprising of Engineering, Management, Medical, Dental, Ayurveda, Paramedical, Pharmacy, Law, Teacher Training, Linguistic Studies, Arts, Science, Commerce, Pre University College',
};

export const MAIN_NAV_ITEMS: NavLinkItem[] = [
  { label: 'HOME', href: '#top' },
  {
    label: 'ABOUT US',
    href: 'https://aiems.edu.in/about-aiems/',
    children: [
      { label: 'About AIEMS', href: 'https://aiems.edu.in/about-aiems/' },
      { label: 'About BVVS', href: 'https://aiems.edu.in/about-bvss/' },
      { label: 'College Profile', href: 'https://aiems.edu.in/college-profile/' },
      { label: 'Vision & Mission', href: 'https://aiems.edu.in/vision-mission/' },
      { label: 'CHAIRMAN’S MESSAGE', href: 'https://aiems.edu.in/chairmans-desk/' },
      { label: 'Principal’s Message', href: 'https://aiems.edu.in/principals-message/' },
      { label: 'Managing Committee of BVVS', href: 'https://aiems.edu.in/sduim-management/' },
      { label: 'Governing Council Members-AIEMS', href: 'https://aiems.edu.in/governing-council-members-aiems/' },
    ],
  },
  {
    label: 'DEPARTMENTS',
    href: 'https://aiems.edu.in/computer-science-and-engineering/',
  },
  {
    label: 'ADMISSIONS',
    href: 'https://aiems.edu.in/admissions/',
    children: [
      { label: 'Admissions Overview', href: 'https://aiems.edu.in/admissions/' },
      { label: 'Admission Contact', href: 'https://aiems.edu.in/admission-contact/' },
    ],
  },
  {
    label: 'FACILITIES',
    href: 'https://aiems.edu.in/library/',
    children: [
      { label: 'LIBRARY', href: 'https://aiems.edu.in/library/' },
      { label: 'HOSTEL', href: 'https://aiems.edu.in/hostel/' },
      {
        label: 'LABORATORY',
        href: 'https://aiems.edu.in/wp-content/uploads/2026/03/Laboratory-Details.pdf',
      },
      {
        label: 'SPORTS',
        href: 'https://aiems.edu.in/wp-content/uploads/2026/03/Sports-2024-jan-to-dec.pdf',
      },
      { label: 'CANTEEN', href: 'https://aiems.edu.in/canteen/' },
      { label: 'TRANSPORTATION', href: 'https://aiems.edu.in/transportation/' },
      { label: 'INTERNET', href: 'https://aiems.edu.in/internet/' },
      {
        label: 'PHYSICALLY CHALLENGED AID',
        href: 'https://aiems.edu.in/physically-challenged-aid/',
      },
    ],
  },
  { label: 'TRAINING & PLACEMENTS', href: 'https://aiems.edu.in/training-placements/' },
  { label: 'IQAC', href: 'https://aiems.edu.in/iqac/' },
  {
    label: 'NAAC',
    href: 'https://aiems.edu.in/naac/',
    children: [
      {
        label: 'NAAC Certificate',
        href: 'https://aiems.edu.in/wp-content/uploads/2025/06/NACC.jpeg',
      },
      {
        label: 'DVV',
        href: 'https://aiems.edu.in/naac/',
        children: [
          {
            label: 'DVV Extended Profile',
            href: 'https://aiems.edu.in/wp-content/uploads/2024/09/DVV-Clarification-History_Extended-ProfileWEB.pdf',
          },
          {
            label: 'DVV Metric Level',
            href: 'https://aiems.edu.in/wp-content/uploads/2024/09/DVV-Clarification-History_Metric-LevelWEB.pdf',
          },
        ],
      },
      {
        label: 'SSR After DVV',
        href: 'https://aiems.edu.in/wp-content/uploads/2024/09/SSR-After-DVV_KACOGN108502.pdf',
      },
      {
        label: 'SSR',
        href: 'https://aiems.edu.in/wp-content/uploads/2024/09/AIEMS-SSR-Final_Uploaded.pdf',
      },
      {
        label: 'IIQA',
        href: 'https://aiems.edu.in/wp-content/uploads/2024/09/AIEMS_IIQA.pdf',
      },
      {
        label: 'Criterion: 1 to 7',
        href: 'https://aiems.edu.in/naac/',
        children: [
          { label: 'Criterion 1', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C1-for-Website.pdf' },
          { label: 'Criterion 2', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C2-for-Website.pdf' },
          { label: 'Criterion 3', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C3-for-Website.pdf' },
          { label: 'Criterion 4', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C4-for-Website.pdf' },
          { label: 'Criterion 5', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C5-for-Website.pdf' },
          { label: 'Criterion 6', href: 'https://aiems.edu.in/wp-content/uploads/2024/10/C6-for-Website.pdf' },
          { label: 'Criterion 7', href: 'https://aiems.edu.in/wp-content/uploads/2024/09/C7-for-Website.pdf' },
        ],
      },
    ],
  },
  {
    label: 'CAREERS',
    href: 'https://aiems.edu.in/careers-amruta-institute-of-engineering-and-management-sciences/',
  },
  {
    label: 'MORE',
    href: 'https://aiems.edu.in/useful-links/',
    children: [
      { label: 'Useful Links', href: 'https://aiems.edu.in/useful-links/' },
      { label: 'Gallery', href: 'https://aiems.edu.in/gallery/' },
      { label: 'Calendar', href: 'https://aiems.edu.in/event-calendar/' },
    ],
  },
  { label: 'CONTACT', href: 'https://aiems.edu.in/contact/' },
];

export const HERO_SLIDES: HeroSlide[] = [
  {
    id: 'slide-campus',
    image: '/assets/hero-campus.jpg',
    alt: 'Amruta Institute of Engineering and Management Sciences campus building in Bidadi, Bengaluru',
    eyebrow: "BVV Sangha's",
    title: 'Amruta Institute of Engineering & Management Sciences',
    ctaLabel: 'Read More',
    ctaHref: 'https://aiems.edu.in/about-aiems/',
    objectPosition: 'center center',
  },
  {
    id: 'slide-aerial',
    image: '/assets/hero-aerial.jpg',
    alt: 'Aerial view of the lush green 14.35-acre AIEMS campus',
    eyebrow: 'AIEMS has more than',
    title: '6 UG & PG Courses',
    ctaLabel: 'Explore Admissions',
    ctaHref: 'https://aiems.edu.in/admissions/',
    objectPosition: 'center center',
  },
  {
    id: 'slide-event',
    image: '/assets/hero-event.jpg',
    alt: 'Students celebrating a cultural stage event at AIEMS Bengaluru',
    eyebrow: "BVV Sangha's",
    title: 'Vibrant Campus Life & Holistic Development',
    objectPosition: 'center 30%',
  },
  {
    id: 'slide-placements',
    image: '/assets/hero-placements.jpg',
    alt: 'AIEMS Department of Training and Placements — Campus Placed 2022–25 students',
    objectPosition: 'center center',
    isBannerGraphic: true,
  },
];

export const BVVS_PARAGRAPHS: string[] = [
  'Amruta Institute of Engineering and Management Sciences (AIEMS) was established in 2008 in Bengaluru and is under the umbrella of Basaveshwara Veerashaiva Vidya Vardhak Sangha (BVVS), Bagalkot—a renowned educational trust with a strong legacy of excellence in education and value-based learning.',
  'AIEMS stands as a realization of the visionary leadership of our Chairman, Dr. Veeranna C. Charantimath, and the divine inspiration of His Holiness Gurubasava Swamiji of Bilur, with a firm commitment to building a world-class institution for technical and management education.',
  'Driven by a mission to promote academic excellence, innovation, ethical leadership, and holistic development, AIEMS is dedicated to empowering students with industry-relevant skills, professional competence, and a global outlook—preparing them to emerge as capable engineers, managers, and responsible citizens in an ever-evolving technological landscape.',
  'The Campus is located on a sprawling 14.35 acres of land surrounded by lush green plantations in Bidadi, Bengaluru City. The institution is affiliated with Visvesvaraya Technological University (VTU), Belagavi, India.',
];

export const DISCOVER_MORE_CARDS: DiscoverCard[] = [
  {
    title: 'Linkages',
    href: 'https://aiems.edu.in/linkages/',
    image: '/assets/academic-block.jpg',
    alt: 'AIEMS academic block representing institutional linkages',
  },
  {
    title: 'Industrial Connect',
    href: 'https://aiems.edu.in/industrial-connect/',
    image: '/assets/discover-placements.jpg',
    alt: 'Students collaborating during an industrial connect session',
  },
  {
    title: 'Centre of Excellence',
    href: 'https://aiems.edu.in/center-of-excellence/',
    image: '/assets/discover-coe.jpg',
    alt: 'AIEMS Toyota Centre of Excellence highlight',
  },
  {
    title: 'Committees',
    href: 'https://aiems.edu.in/committees/',
    image: '/assets/discover-linkages.jpg',
    alt: 'Institutional committees at AIEMS',
  },
  {
    title: 'Testimonials',
    href: 'https://aiems.edu.in/testimonials/',
    image: '/assets/discover-about.jpg',
    alt: 'Student and alumni testimonials at AIEMS',
  },
  {
    title: 'Mandatory Disclosure',
    href: 'https://aiems.edu.in/mandatory-disclosure/',
    image: '/assets/discover-p1.jpg',
    alt: 'Mandatory disclosure documents at AIEMS',
  },
];

export const NEWS_UPDATES: NewsItem[] = [
  {
    title: 'Calendar of Events',
    subtitle: 'AIEMS Academic Calendar',
    href: 'https://aiems.edu.in/institute-academic-calendar/',
  },
  {
    title: 'AMRUTA VAANI',
    subtitle: 'Amruta Vaani Annual News Letter',
    href: 'https://aiems.edu.in/wp-content/uploads/2025/06/Amrutavaani-Newsletter-Quarter-1.pdf',
  },
  {
    title: 'Calendar of Events',
    subtitle: 'VTU Academic Calendar',
    href: 'https://vtu.ac.in/en/academic-calendar/',
  },
  {
    title: 'Syllabus',
    subtitle: 'UG, PG',
    href: 'https://vtu.ac.in/en/b-e-scheme-syllabus/',
  },
];

export const WHY_CHOOSE_POINTS: string[] = [
  'Qualified, experienced and dedicated staff',
  'State-of-the-art laboratory facilities',
  'Library facility with internet access and VTU e-consortium journals',
  '24 x 7 Wi-Fi enabled campus with CCTV surveillance',
  'VTU approved Research Centre',
  'Entrepreneurship Development Cell',
  'AIEMS – Toyota Centre of Excellence (COE)',
  'Only academic member of the Bidadi Industries Association (BIA)',
  'Strong Industry – Institute collaboration – MOU signed with 27+ industries',
  'More than 82% placements',
  'Scholarships to meritorious students',
  'Spacious, well-furnished separate hostels for boys & girls with attached bathroom & lift facility',
  'Spacious, well-designed canteen with hygienic food',
  'Transportation facility from places around AIEMS and Bengaluru (Free from Bidadi to college)',
  'Well connected by train, KSRTC & BMTC services',
  'Serene & lush campus, ideal for education with student-centric environment',
];

export const VISION_TEXT =
  'To create an engineering Institution of global standards, which will nurture world-class students, imbibed in human values who will be trend-setters.';

export const MISSION_POINTS: string[] = [
  'To redefine engineering education to fulfill tomorrow’s needs.',
  'To create a world-class engineering and management institute that sets a benchmark for education.',
  'To attract the best faculty interested in education & research.',
  'To facilitate the manifestation of the inner strengths of students and create responsive, global citizens.',
];

export const BEST_PRACTICES: BestPractice[] = [
  {
    number: 1,
    title: 'Evening Prep Classes.',
    inception: 'Year of Inception: 2021',
    status: 'Yes, this practice still continuing.',
    objectives: [
      'Encourage deeper interaction with academic subjects beyond regular lectures.',
      'Help students set and track personal academic goals.',
      'Foster independent and self-directed learning habits.',
      'Provide structured faculty guidance and mentorship.',
      'Improve overall academic performance and examination grades.',
      'Reinforce experiential and practical understanding of concepts.',
      'Prepare learners to address real-time academic and industry challenges.',
    ],
  },
  {
    number: 2,
    title: 'Project-Based Learning.',
    inception: 'Year of Inception: 2022',
    status: 'Yes, this practice still continuing.',
    objectives: [
      'Introduce practical project experience starting from the first year.',
      'Provide faculty-guided hands-on engineering and management work.',
      'Build teamwork through collaborative groups of 5–10 members.',
      'Strengthen problem-solving, critical thinking, and innovation skills.',
      'Connect classroom concepts directly to real-world applications.',
    ],
  },
];

export const FOOTER_COLUMNS: { heading: string; links: NavLinkItem[] }[] = [
  {
    heading: 'Useful Links',
    links: [
      { label: 'AIEMS Advantages', href: 'https://aiems.edu.in/aiems-advantages/' },
      { label: 'Life at AIEMS', href: 'https://aiems.edu.in/university-life/' },
      { label: 'Center of Excellence', href: 'https://aiems.edu.in/center-of-excellence/' },
      { label: 'Committees', href: 'https://aiems.edu.in/committees/' },
    ],
  },
  {
    heading: 'Departments',
    links: [
      { label: 'PG Programs', href: 'https://aiems.edu.in/mba/' },
      { label: 'UG Programs', href: 'https://aiems.edu.in/computer-science-and-engineering/' },
      { label: 'Diploma Programs', href: 'https://aiems.edu.in/diploma-in-civil-engineering/' },
      { label: 'Financial Aid', href: 'https://aiems.edu.in/scholarships/' },
      { label: 'Hostel', href: 'https://aiems.edu.in/hostel/' },
    ],
  },
  {
    heading: 'HELP & SUPPORT',
    links: [
      { label: 'Grievance Redressal', href: 'https://aiems.edu.in/grievance-redressal/' },
      {
        label: 'Feedback',
        href: 'https://aiems.edu.in/wp-content/uploads/2024/10/STUDENTS-feedback-AIeMS.pdf',
      },
      { label: 'Safety Tips', href: 'https://aiems.edu.in/physically-challenged-aid/' },
      { label: 'Contact Us', href: 'https://aiems.edu.in/contact/' },
      { label: 'FAQ’s', href: 'https://aiems.edu.in/admissions/' },
    ],
  },
];

export const CHATBOT_SUGGESTED_QUESTIONS: string[] = [
  'What courses and departments does AIEMS offer?',
  'How can I apply for B.E. or MBA admission?',
  'Tell me about placements and recruiters at AIEMS.',
  'What hostel, transport, and library facilities are available?',
  'Where is AIEMS located and how do I contact the college?',
  'What scholarships or fee details are available?',
];

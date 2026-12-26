/**
 * Official AIEMS faculty & staff portrait lookup across all 6 engineering departments
 * (CSE, AIML, Civil, ECE, ISE, Mechanical).
 * Local portraits live under /assets/faculty/ (placeholder silhouettes on the official site
 * are mapped to `null` so the UI renders a clean circular initials avatar instead).
 */
export const FACULTY_PHOTOS: Record<string, string | null> = {
  // --- Principal & HOD aliases (English & Kannada) ---
  'dr. santosh m muranal': '/assets/faculty/santosh-murnal.jpg',
  'dr. santosh murnal': '/assets/faculty/santosh-murnal.jpg',
  'ಡಾ. ಸಂತೋಷ್ ಎಂ. ಮುರನಾಳ': '/assets/faculty/santosh-murnal.jpg',

  // --- CSE (23 official portraits) ---
  'dr. mahantesh mathapati': '/assets/faculty/mahantesh-mathapati.jpg',
  'ಡಾ. ಮಹಂತೇಶ್ ಮಠಪತಿ': '/assets/faculty/mahantesh-mathapati.jpg',
  'dr. sridhara s b': '/assets/faculty/sridhara-sb.jpg',
  'dr. chhaya s dule': '/assets/faculty/chhaya-s-dule.jpg',
  'mr. srinivasa r': '/assets/faculty/srinivasa-r.jpg',
  'mr. anil kumar k': '/assets/faculty/anil-kumar-k.jpg',
  'mrs. kavya b k': '/assets/faculty/kavya-bk.jpg',
  'mr. manjunatha t n': '/assets/faculty/manjunatha-tn.jpg',
  'mr. saravana m k': '/assets/faculty/saravana-mk.jpg',
  'mrs. jayashree': '/assets/faculty/jayashree.jpg',
  'mrs. shruthi m h': '/assets/faculty/shruthi-mh.jpg',
  'mr. binly das': '/assets/faculty/binly-das.jpg',
  'mr. sumantra dutta': '/assets/faculty/sumantra-dutta.jpg',
  'ms. priyanka': '/assets/faculty/priyanka.jpg',
  'mr. nayan das': '/assets/faculty/nayan-das.jpg',
  'ms. nirmitha s': '/assets/faculty/nirmitha-s.jpg',
  'ms. nayana r': '/assets/faculty/nayana-r.jpg',
  'mr. krishnamurthi': '/assets/faculty/krishnamurthi.jpg',
  'mrs. deepthi c s': '/assets/faculty/deepthi-cs.jpg',
  'ms. aishwarya': '/assets/faculty/aishwarya.jpg',
  'ms. shilpa m': '/assets/faculty/shilpa-m.jpg',
  'ms. haripriya': '/assets/faculty/haripriya.jpg',
  'mr. kushal n': '/assets/faculty/kushal-n.jpg',
  'mr. sridhar': '/assets/faculty/sridhar.jpg',

  // --- AIML (6 portraits + 3 initials fallbacks) ---
  'prof. shreyas shivananjappa': '/assets/faculty/shreyas-shivananjappa.jpg',
  'ಪ್ರೊ. ಶ್ರೇಯಸ್ ಶಿವನಂಜಪ್ಪ': '/assets/faculty/shreyas-shivananjappa.jpg',
  'dr. m.s. nagananda': null,
  'dr. sanjana prasad': '/assets/faculty/sanjana-prasad.jpg',
  'mrs. sangeetha n': '/assets/faculty/sangeetha-n.jpg',
  'pasupuleti rohith kumar': '/assets/faculty/pasupuleti-rohith-kumar.jpg',
  'prof. kavya a d': '/assets/faculty/kavya-ad.jpg',
  'kavya a d': '/assets/faculty/kavya-ad.jpg',
  'shilpa devaraddi': '/assets/faculty/shilpa-devaraddi.jpg',
  'banu priya': null,
  'mr. manjunath tambur': '/assets/faculty/manjunath-tambur.jpg',

  // --- Civil (8 portraits incl. Principal + 4 initials fallbacks) ---
  'dr. akshata anand mulgund': '/assets/faculty/akshata-anand-mulgund.jpg',
  'ಡಾ. ಅಕ್ಷತಾ ಆನಂದ್ ಮುಲಗುಂದ': '/assets/faculty/akshata-anand-mulgund.jpg',
  'ms. deepika k p': '/assets/faculty/deepika-kp.jpg',
  'mr. m rudramurthy': '/assets/faculty/m-rudramurthy.jpg',
  'mrs. arpitha g.c': '/assets/faculty/arpitha-gc.jpg',
  'ms. rashmi b m': '/assets/faculty/rashmi-bm.jpg',
  'ms. rakshitha g': '/assets/faculty/rakshitha-g.jpg',
  'mr. prasad k n': '/assets/faculty/prasad-kn.jpg',
  'dr. mallikarjuna ujjini': null,
  'kadiravan': null,
  'shivamurthaiah': null,
  'lakshman': null,

  // --- ECE (12 portraits + 4 initials fallbacks) ---
  'dr. veeresh patil': '/assets/faculty/veeresh-patil.jpg',
  'ಡಾ. ವೀರೇಶ್ ಪಾಟೀಲ್': '/assets/faculty/veeresh-patil.jpg',
  'dr. pratibhadevi t': '/assets/faculty/pratibhadevi-t.jpg',
  'dr. anitha n': '/assets/faculty/anitha-n.jpg',
  'prof. madhusudan s': '/assets/faculty/madhusudan-s.jpg',
  'prof. rekha s': '/assets/faculty/rekha-s.jpg',
  'prof. rashmi s': '/assets/faculty/rashmi-s.jpg',
  'prof. chethana s': '/assets/faculty/chethana-s.jpg',
  'mr. prashanth katageri': null,
  'prof. jayaprasad k m': '/assets/faculty/jayaprasad-km.jpg',
  'prof. chethankumara siddaraju': null,
  'prof. vasanth kumar reddy g': '/assets/faculty/vasanth-kumar-reddy-g.jpg',
  'prof. poornima s': '/assets/faculty/poornima-s.jpg',
  'nagaraj shastri': null,
  'prabhu': null,
  'siddalingesh jalageri': '/assets/faculty/siddalingesh-jalageri.jpg',
  'mallapa': '/assets/faculty/mallapa.jpg',

  // --- ISE (9 unique portraits + shared kavya-ad.jpg) ---
  'dr. b.i.d. kumar': '/assets/faculty/bid-kumar.jpg',
  'dr. b i d kumar': '/assets/faculty/bid-kumar.jpg',
  'ಡಾ. ಬಿ.ಐ.ಡಿ. ಕುಮಾರ್': '/assets/faculty/bid-kumar.jpg',
  'dr. rajasekharaiah k m': '/assets/faculty/rajasekharaiah-km.jpg',
  'prof. naganagouda k h': '/assets/faculty/naganagouda-kh.jpg',
  'prof. gobinath d': '/assets/faculty/gobinath-d.jpg',
  'prof. uttham h': '/assets/faculty/uttham-h.jpg',
  'prof. rimpi d': '/assets/faculty/rimpi-d.jpg',
  'krantikumar r bhure': '/assets/faculty/krantikumar-r-bhure.jpg',
  'soubhaghyalakshmi math': '/assets/faculty/soubhaghyalakshmi-math.jpg',
  'vismaya': '/assets/faculty/vismaya.jpg',

  // --- Mechanical (7 portraits + 5 initials fallbacks) ---
  'dr. rajeshwar s. kadadevaramath': '/assets/faculty/rajeshwar-kadadevaramath.jpg',
  'dr. rajeshwar kadadevaramath': '/assets/faculty/rajeshwar-kadadevaramath.jpg',
  'ಡಾ. ರಾಜೇಶ್ವರ್ ಎಸ್. ಕಡದೇವರಮಠ': '/assets/faculty/rajeshwar-kadadevaramath.jpg',
  'ಡಾ. ರಾಜೇಶ್ವರ್ ಕಡದೇವರಮಠ': '/assets/faculty/rajeshwar-kadadevaramath.jpg',
  'dr. vinod kumar biradar': '/assets/faculty/vinod-kumar-biradar.jpg',
  'prof. kari ramakrishna': '/assets/faculty/kari-ramakrishna.jpg',
  'mr. kari ramakrishna': '/assets/faculty/kari-ramakrishna.jpg',
  'mr. nagappa pattanashetti': '/assets/faculty/nagappa-pattanashetti.jpg',
  'mr. manjunath k': '/assets/faculty/manjunath-k.jpg',
  'mr. kotresh u': '/assets/faculty/kotresh-u.jpg',
  'ayushkumar salimath': '/assets/faculty/ayushkumar-salimath.jpg',
  'mr. rohan vaijapur': null,
  'mrs. akarsha kadadevarmath': null,
  'abhijit d s': null,
  'santosh e': null,
  'mahantesh gundappa kumbar': null,

  // --- MBA (13 official portraits + 1 initials fallback) ---
  'dr. manjunath s': '/assets/faculty/manjunath-s-mba.jpg',
  'ಡಾ. ಮಂಜುನಾಥ್ ಎಸ್': '/assets/faculty/manjunath-s-mba.jpg',
  'prof. john bruno': '/assets/faculty/john-bruno.jpg',
  'mrs. neelam r. patil': '/assets/faculty/neelam-patil.jpg',
  'mr. kiran suraj': '/assets/faculty/kiran-suraj.jpg',
  'mrs. shruthi a': '/assets/faculty/shruthi-a.jpg',
  'mr. rohitheshwar l': '/assets/faculty/rohitheshwar-l.jpg',
  'prof. vaibhav s arwade': '/assets/faculty/vaibhav-arwade.jpg',
  'mrs. rashmi koti': '/assets/faculty/rashmi-koti.jpg',
  'ms. dhanushree r': null,
  'dr. lakshmanan paul rajan': '/assets/faculty/lakshmanan-paul-rajan.jpg',
  'dr. c panduranga bhatta': '/assets/faculty/panduranga-bhatta.jpg',
  'ms. kavitha lakshminarayan': '/assets/faculty/kavitha-lakshminarayan.jpg',
  'mr. nanda jogi': '/assets/faculty/nanda-jogi.jpg',
  'mrs. soubhagyamma': '/assets/faculty/soubhagyamma.jpg',

  // --- Basic Science (15 unique + shared Shreyas + 1 initials fallback) ---
  'dr. chethan rao': '/assets/faculty/chethan-rao.jpg',
  'dr. kusuma k b': '/assets/faculty/kusuma-kb.jpg',
  'mr. siddaramanna': '/assets/faculty/siddaramanna.jpg',
  'mr. rakesh b.r': '/assets/faculty/rakesh-br.jpg',
  'ms. roopini b m': '/assets/faculty/roopini-bm.jpg',
  'ms. keerthana r k': '/assets/faculty/keerthana-rk.jpg',
  'ms. smitha patil': '/assets/faculty/smitha-patil.jpg',
  'mrs. lavanya s': '/assets/faculty/lavanya-s.jpg',
  'ms. rekha g m': '/assets/faculty/rekha-gm.jpg',
  'ms. prarthana h s': '/assets/faculty/prarthana-hs.jpg',
  'ms. soumya teggi': '/assets/faculty/soumya-teggi.jpg',
  'mr. prakash': '/assets/faculty/prakash-bs.jpg',
  'ms. dakshatha j': '/assets/faculty/dakshatha-j.jpg',
  'ms. prathiksha c i': '/assets/faculty/prathiksha-ci.jpg',
  'mr. varuan': null,

  // --- Admin Staff (initials fallbacks) ---
  'dr. pradeep n e': null,
  'lakshmi h p': null,
  'vishwas': null,
  'karthik': null,
  'ravindra': null,
  'sandeep kumar': null,
  'vijayalakshmi': null,
  'parvathi k m': null,
  'satish': null,
  'guruprasad': null,
};

// Sort longest-first so shorter names (e.g. "mr. sridhar", "kavya a d") never shadow longer ones
const SORTED_FACULTY_ENTRIES: Array<{ key: string; src: string | null; re: RegExp }> = Object.entries(
  FACULTY_PHOTOS,
)
  .sort(([a], [b]) => b.length - a.length)
  .map(([key, src]) => {
    const escaped = key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return {
      key,
      src,
      re: new RegExp(`(?:^|[^a-zA-Z])${escaped}(?=$|[^a-zA-Z])`, 'i'),
    };
  });

/**
 * Returns the local portrait path (or `null` for initials fallback) + display name
 * if a bullet line mentions a known AIEMS faculty or staff member.
 */
export function matchFacultyPhoto(line: string): { src: string | null; name: string } | null {
  const lower = line.toLowerCase();
  for (const entry of SORTED_FACULTY_ENTRIES) {
    if (entry.re.test(lower)) {
      return { src: entry.src, name: entry.key };
    }
  }
  return null;
}

/**
 * Single branding & contact configuration for the chatbot.
 * To adapt this chatbot to another college or organization, update the values here
 * along with `backend/knowledge_base/*.txt` and `frontend/src/chatbot/starterPrompts.ts`.
 */
export const BOT_CONFIG = {
  name: 'AURA',
  fullName: 'AIEMS Unified Retrieval Assistant',
  institutionShort: 'AIEMS Bengaluru',
  logoSrc: '/assets/footer-logo.png',
  logoAlt: 'AIEMS',
  websiteUrl: 'https://aiems.edu.in/',
  websiteLabel: 'aiems.edu.in',
  admissionsPhoneHref: 'tel:+919036568150',
  admissionsEmailHref: 'mailto:principal@aiems.edu.in',
  collegeCodeDefault: 'E168',
  welcomeMessage:
    "Hi! I'm **AURA**, your assistant for AIEMS Bengaluru.\n\nAsk me about courses, admissions, fees, placements, hostel, library, transport, or contact details.",
  privacyNotice:
    'Chats may be logged anonymously to improve AURA; voice uses cloud transcription.',
} as const;

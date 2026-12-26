import { SITE_INFO } from '@/homepage/homepageData';

/**
 * Fixed vertical right-edge "Enquire Now!" button matching the official AIEMS portal.
 * Positioned at vertical center so it never collides with the bottom-right AI chatbot.
 */
export function EnquireTab() {
  return (
    <a
      href={SITE_INFO.admissionPortalUrl}
      target="_blank"
      rel="noopener noreferrer"
      className="fixed top-1/2 right-0 z-30 hidden -translate-y-1/2 items-center justify-center rounded-l-md bg-[#038137] px-2.5 py-4 text-[13px] font-semibold tracking-wide text-white shadow-lg transition-colors hover:bg-[#02662b] sm:flex"
      style={{ writingMode: 'vertical-rl', transform: 'translateY(-50%) rotate(180deg)' }}
    >
      Enquire Now!
    </a>
  );
}

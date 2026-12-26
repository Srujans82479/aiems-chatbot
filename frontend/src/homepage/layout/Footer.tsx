import { ArrowUp } from 'lucide-react';
import { FOOTER_COLUMNS, SITE_INFO } from '@/homepage/homepageData';

export function Footer() {
  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <footer className="relative bg-[#181818] text-white">
      <div className="mx-auto max-w-[1320px] px-5 pt-14 pb-16 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-2 lg:grid-cols-4 lg:gap-8">
          {/* Column 1: Logo & Contact */}
          <div className="flex flex-col">
            <a href="#top" className="mb-8 inline-block w-fit">
              <img
                src="/assets/footer-logo.png"
                alt="AIEMS Bengaluru crest logo"
                className="h-[69px] w-[69px] rounded-full bg-white object-contain p-0.5"
              />
            </a>
            <address className="not-italic text-[14px] leading-relaxed text-[#a6a6a6]">
              {SITE_INFO.addressLines.map((line) => (
                <span key={line} className="block">
                  {line}
                </span>
              ))}
            </address>
            <div className="mt-5 space-y-1.5 text-[14px] text-white">
              <a
                href="tel:+919141201831"
                className="block transition-colors hover:text-[#51be78]"
              >
                {SITE_INFO.footerPhone}
              </a>
              <a
                href={`mailto:${SITE_INFO.email}`}
                className="block transition-colors hover:text-[#51be78]"
              >
                {SITE_INFO.email}
              </a>
            </div>
            <div className="mt-5 h-[2px] w-full bg-[#3db166]" aria-hidden="true" />
          </div>

          {/* Columns 2–4: Useful Links, Departments, Help & Support */}
          {FOOTER_COLUMNS.map((column) => (
            <div key={column.heading} className="flex flex-col">
              <h3 className="text-[16px] font-bold text-white">{column.heading}</h3>
              <div className="mt-3 mb-5 h-[2px] w-full bg-[#3db166]" aria-hidden="true" />
              <ul className="space-y-3">
                {column.links.map((link) => (
                  <li key={link.label}>
                    <a
                      href={link.href}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[14px] text-[#9b9b9b] transition-colors hover:text-white"
                    >
                      {link.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>

      {/* Scroll-to-top button placed cleanly at bottom-left so it never overlaps the chatbot */}
      <button
        type="button"
        onClick={scrollToTop}
        aria-label="Scroll to top"
        className="fixed bottom-5 left-5 z-30 hidden h-10 w-10 items-center justify-center rounded-full bg-white/95 text-[#192f59] shadow-md ring-1 ring-slate-200 transition-transform hover:-translate-y-0.5 hover:bg-white md:inline-flex"
      >
        <ArrowUp className="h-4 w-4" />
      </button>
    </footer>
  );
}

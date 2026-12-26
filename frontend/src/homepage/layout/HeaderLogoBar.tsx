import { Menu, X } from 'lucide-react';
import { SITE_INFO } from '@/homepage/homepageData';

interface HeaderLogoBarProps {
  mobileMenuOpen: boolean;
  onToggleMobileMenu: () => void;
}

export function HeaderLogoBar({ mobileMenuOpen, onToggleMobileMenu }: HeaderLogoBarProps) {
  return (
    <header className="w-full bg-white shadow-[0_1px_0_rgba(0,0,0,0.06)]">
      <div className="mx-auto flex max-w-[1380px] items-center justify-between px-4 py-2.5 lg:px-6 lg:py-2">
        <a
          href="#top"
          className="flex shrink-0 items-center gap-3"
          aria-label={`${SITE_INFO.name} homepage`}
        >
          <img
            src="/assets/aiems-header-logo.png"
            alt="BVV Sangha's Amruta Institute of Engineering and Management Sciences, Bengaluru"
            className="h-10 w-auto max-w-[215px] object-contain sm:h-12 sm:max-w-[380px] md:h-[58px] md:max-w-[500px]"
          />
        </a>

        {/* Mobile enroll quick link + hamburger menu */}
        <div className="flex items-center gap-2 lg:hidden">
          <a
            href={SITE_INFO.enrollUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded bg-[#f36b3b] px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-[#de5829] sm:inline-flex"
          >
            Enroll
          </a>
          <button
            type="button"
            onClick={onToggleMobileMenu}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileMenuOpen}
            className="inline-flex h-10 w-10 items-center justify-center rounded-md border border-slate-200 text-[#192f59] transition-colors hover:bg-slate-100"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>
    </header>
  );
}

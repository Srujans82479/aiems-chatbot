import { Facebook, Instagram, Mail, Phone, Twitter, UserRound } from 'lucide-react';
import { SITE_INFO, TOP_UTILITY_LINKS } from '@/homepage/homepageData';

export function TopUtilityBar() {
  return (
    <div className="hidden w-full bg-[#192f59] text-white md:block">
      <div className="mx-auto flex h-12 max-w-[1380px] items-center justify-between px-4 lg:px-6">
        {/* Left contact info */}
        <div className="flex items-center gap-3 text-[13px] text-white/90">
          <a
            href={`mailto:${SITE_INFO.email}`}
            className="inline-flex items-center gap-1.5 transition-colors hover:text-[#f36b3b]"
          >
            <Mail className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{SITE_INFO.email}</span>
          </a>
          <span className="text-white/40" aria-hidden="true">
            |
          </span>
          <a
            href="tel:+919036568150"
            className="inline-flex items-center gap-1.5 transition-colors hover:text-[#f36b3b]"
          >
            <Phone className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{SITE_INFO.phones}</span>
          </a>
        </div>

        {/* Right utility links, social icons, Enroll Now CTA, profile */}
        <div className="flex items-center gap-4 lg:gap-5">
          <nav aria-label="Utility navigation" className="hidden items-center gap-4 xl:flex">
            {TOP_UTILITY_LINKS.map((link) => (
              <a
                key={link.label}
                href={link.href}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[13px] text-white/90 transition-colors hover:text-[#f36b3b]"
              >
                {link.label}
              </a>
            ))}
          </nav>

          <div className="flex items-center gap-2.5 text-white/90">
            <a
              href={SITE_INFO.social.facebook}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="AIEMS on Facebook"
              className="transition-colors hover:text-[#f36b3b]"
            >
              <Facebook className="h-3.5 w-3.5" />
            </a>
            <a
              href={SITE_INFO.social.twitter}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="AIEMS on X (Twitter)"
              className="transition-colors hover:text-[#f36b3b]"
            >
              <Twitter className="h-3.5 w-3.5" />
            </a>
            <a
              href={SITE_INFO.social.instagram}
              target="_blank"
              rel="noopener noreferrer"
              aria-label="AIEMS on Instagram"
              className="transition-colors hover:text-[#f36b3b]"
            >
              <Instagram className="h-3.5 w-3.5" />
            </a>
          </div>

          <a
            href={SITE_INFO.enrollUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-12 items-center bg-[#f36b3b] px-5 text-[13px] font-semibold text-white transition-colors hover:bg-[#de5829]"
          >
            Enroll Now
          </a>

          <a
            href={SITE_INFO.profileUrl}
            target="_blank"
            rel="noopener noreferrer"
            aria-label="Student portal profile"
            className="inline-flex h-7 w-7 items-center justify-center rounded-full border border-white/60 text-white transition-colors hover:border-[#f36b3b] hover:text-[#f36b3b]"
          >
            <UserRound className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>
    </div>
  );
}

import { useState } from 'react';
import { EnquireTab } from '@/homepage/layout/EnquireTab';
import { Footer } from '@/homepage/layout/Footer';
import { HeaderLogoBar } from '@/homepage/layout/HeaderLogoBar';
import { MainNavbar } from '@/homepage/layout/MainNavbar';
import { TopMarqueeBar } from '@/homepage/layout/TopMarqueeBar';
import { TopUtilityBar } from '@/homepage/layout/TopUtilityBar';
import { AboutBVVSSection } from '@/homepage/sections/AboutBVVSSection';
import { AdmissionBanner } from '@/homepage/sections/AdmissionBanner';
import { DiscoverMoreSection } from '@/homepage/sections/DiscoverMoreSection';
import { HeroCarousel } from '@/homepage/sections/HeroCarousel';
import { InfoTabsSection } from '@/homepage/sections/InfoTabsSection';
import { NewsUpdatesBar } from '@/homepage/sections/NewsUpdatesBar';
import { PlacementsBanner } from '@/homepage/sections/PlacementsBanner';
import { VideoTourSection } from '@/homepage/sections/VideoTourSection';

/**
 * Standalone reconstruction of the official AIEMS Bengaluru homepage.
 * Kept separate from `src/chatbot/` so AURA can be reused on any website.
 */
export function AIEMSHomepage() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <div className="min-h-screen bg-white text-[#222222]">
      {/* Skip link for keyboard accessibility */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:rounded focus:bg-[#192f59] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-white"
      >
        Skip to main content
      </a>

      <TopMarqueeBar />
      <TopUtilityBar />
      <HeaderLogoBar
        mobileMenuOpen={mobileMenuOpen}
        onToggleMobileMenu={() => setMobileMenuOpen((prev) => !prev)}
      />
      <MainNavbar
        mobileMenuOpen={mobileMenuOpen}
        onCloseMobileMenu={() => setMobileMenuOpen(false)}
      />

      <main id="main-content">
        <HeroCarousel />
        <AdmissionBanner />
        <AboutBVVSSection />
        <PlacementsBanner />
        <DiscoverMoreSection />
        <NewsUpdatesBar />
        <VideoTourSection />
        <InfoTabsSection />
      </main>

      <Footer />
      <EnquireTab />
    </div>
  );
}

import { useState } from 'react';
import { EnquireTab } from '@/components/layout/EnquireTab';
import { Footer } from '@/components/layout/Footer';
import { HeaderLogoBar } from '@/components/layout/HeaderLogoBar';
import { MainNavbar } from '@/components/layout/MainNavbar';
import { TopMarqueeBar } from '@/components/layout/TopMarqueeBar';
import { TopUtilityBar } from '@/components/layout/TopUtilityBar';
import { AboutBVVSSection } from '@/components/sections/AboutBVVSSection';
import { AdmissionBanner } from '@/components/sections/AdmissionBanner';
import { DiscoverMoreSection } from '@/components/sections/DiscoverMoreSection';
import { HeroCarousel } from '@/components/sections/HeroCarousel';
import { InfoTabsSection } from '@/components/sections/InfoTabsSection';
import { NewsUpdatesBar } from '@/components/sections/NewsUpdatesBar';
import { PlacementsBanner } from '@/components/sections/PlacementsBanner';
import { VideoTourSection } from '@/components/sections/VideoTourSection';
import { ChatWidget } from '@/components/chatbot/ChatWidget';

export function App() {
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
      <ChatWidget />
    </div>
  );
}

export default App;

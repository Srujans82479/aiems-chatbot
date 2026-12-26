import { useState } from 'react';
import { ExternalLink } from 'lucide-react';
import {
  BEST_PRACTICES,
  MISSION_POINTS,
  SITE_INFO,
  VISION_TEXT,
  WHY_CHOOSE_POINTS,
} from '@/homepage/homepageData';
import { cn } from '@/lib/utils';

type TabKey = 'why' | 'vision' | 'mission' | 'practices';

const TABS: { key: TabKey; label: string }[] = [
  { key: 'why', label: 'Why Choose AIEMS?' },
  { key: 'vision', label: 'Vision' },
  { key: 'mission', label: 'Mission' },
  { key: 'practices', label: 'Practices' },
];

export function InfoTabsSection() {
  const [activeTab, setActiveTab] = useState<TabKey>('why');

  return (
    <section
      aria-label="Institutional strengths, vision, mission and best practices"
      className="w-full bg-[#efefef] py-12 sm:py-16"
    >
      <div className="mx-auto max-w-[1160px] px-4 sm:px-6">
        {/* Horizontal tab strip matching official Kingster layout */}
        <div
          role="tablist"
          aria-label="About AIEMS tabs"
          className="flex flex-wrap justify-start gap-1 sm:justify-center"
        >
          {TABS.map((tab) => {
            const isActive = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                role="tab"
                id={`tab-${tab.key}`}
                aria-selected={isActive}
                aria-controls={`panel-${tab.key}`}
                onClick={() => setActiveTab(tab.key)}
                className={cn(
                  'px-5 py-3.5 text-[14px] font-semibold transition-colors sm:px-8 sm:text-[15.5px]',
                  isActive
                    ? 'bg-white text-[#222222] shadow-xs'
                    : 'bg-[#e6e6e6]/80 text-[#777777] hover:bg-white/70 hover:text-[#192f59]',
                )}
              >
                {tab.label}
              </button>
            );
          })}
        </div>

        {/* Active white tab panel */}
        <div className="bg-white px-6 py-9 shadow-xs sm:px-10 sm:py-12">
          {activeTab === 'why' && (
            <div
              id="panel-why"
              role="tabpanel"
              aria-labelledby="tab-why"
              className="grid grid-cols-1 items-center gap-8 md:grid-cols-12"
            >
              <div className="flex justify-center md:col-span-4">
                <img
                  src="/assets/bvvs-crest.jpg"
                  alt="BVVS Emblem"
                  className="h-auto w-[190px] object-contain sm:w-[240px]"
                />
              </div>
              <div className="md:col-span-8">
                <ol className="list-decimal space-y-1.5 pl-5 text-[14.5px] leading-relaxed text-[#6b7280] sm:text-[15px]">
                  {WHY_CHOOSE_POINTS.map((point) => (
                    <li key={point} className="pl-1">
                      {point}
                    </li>
                  ))}
                </ol>
              </div>
            </div>
          )}

          {activeTab === 'vision' && (
            <div
              id="panel-vision"
              role="tabpanel"
              aria-labelledby="tab-vision"
              className="mx-auto max-w-3xl py-6 text-center"
            >
              <h3 className="mb-4 text-2xl font-bold text-[#314e85]">Vision</h3>
              <blockquote className="text-lg leading-relaxed font-medium text-[#374151] sm:text-xl">
                “{VISION_TEXT}”
              </blockquote>
            </div>
          )}

          {activeTab === 'mission' && (
            <div
              id="panel-mission"
              role="tabpanel"
              aria-labelledby="tab-mission"
              className="mx-auto max-w-3xl py-4"
            >
              <h3 className="mb-5 text-2xl font-bold text-[#314e85]">Mission</h3>
              <ol className="list-decimal space-y-3 pl-6 text-[15.5px] leading-relaxed text-[#4b5563]">
                {MISSION_POINTS.map((point) => (
                  <li key={point} className="pl-1">
                    {point}
                  </li>
                ))}
              </ol>
            </div>
          )}

          {activeTab === 'practices' && (
            <div
              id="panel-practices"
              role="tabpanel"
              aria-labelledby="tab-practices"
              className="mx-auto max-w-4xl space-y-7 py-2"
            >
              <h3 className="text-2xl font-bold text-[#314e85]">Best Practices</h3>
              {BEST_PRACTICES.map((practice) => (
                <article
                  key={practice.number}
                  className="rounded-md border border-slate-200 bg-slate-50/60 p-5"
                >
                  <h4 className="text-lg font-semibold text-[#192f59]">
                    {practice.number}. {practice.title}
                  </h4>
                  <div className="mt-1 flex flex-wrap gap-x-5 gap-y-1 text-xs font-medium text-[#3db166]">
                    <span>{practice.inception}</span>
                    <span>{practice.status}</span>
                  </div>
                  <ul className="mt-3 list-disc space-y-1.5 pl-5 text-[14.5px] leading-relaxed text-[#4b5563]">
                    {practice.objectives.map((obj) => (
                      <li key={obj}>{obj}</li>
                    ))}
                  </ul>
                </article>
              ))}
              <div>
                <a
                  href={SITE_INFO.bestPracticesPdf}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#192f59] underline decoration-[#3db166] underline-offset-4 hover:text-[#f36b3b]"
                >
                  <span>Link for more details</span>
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

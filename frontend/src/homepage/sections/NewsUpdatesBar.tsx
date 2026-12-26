import { ExternalLink, Newspaper } from 'lucide-react';
import { NEWS_UPDATES } from '@/homepage/homepageData';

/**
 * Matches the official AIEMS responsive "News & Updates" vertical scrolling widget
 * (visible on mobile viewports, hidden on desktop/tablet just like the reference homepage).
 */
export function NewsUpdatesBar() {
  const loopedItems = [...NEWS_UPDATES, ...NEWS_UPDATES];

  return (
    <section
      aria-labelledby="news-updates-heading"
      className="block border-y border-slate-200 bg-[#f8fafc] px-4 py-8 lg:hidden"
    >
      <div className="mx-auto max-w-md">
        <div className="mb-3 flex items-center gap-2 text-[#192f59]">
          <Newspaper className="h-5 w-5 text-[#dc4444]" aria-hidden="true" />
          <h2 id="news-updates-heading" className="text-lg font-bold">
            News &amp; Updates
          </h2>
        </div>

        <div className="relative h-[200px] overflow-hidden rounded-lg border border-slate-200 bg-white shadow-xs">
          <ul className="aiems-vertical-track divide-y divide-slate-100">
            {loopedItems.map((item, idx) => (
              <li key={`${item.title}-${idx}`} className="px-4 py-3">
                <a
                  href={item.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="group flex items-start justify-between gap-3"
                >
                  <div>
                    <p className="text-sm font-semibold text-[#192f59] group-hover:text-[#dc4444]">
                      {item.title}
                    </p>
                    <p className="mt-0.5 text-xs text-slate-600">{item.subtitle}</p>
                  </div>
                  <ExternalLink className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400 group-hover:text-[#dc4444]" />
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

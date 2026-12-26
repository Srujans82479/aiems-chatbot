import { SITE_INFO } from '@/homepage/homepageData';

export function TopMarqueeBar() {
  const repeated = Array.from({ length: 6 }, () => SITE_INFO.name);

  return (
    <div
      id="top"
      className="w-full overflow-hidden bg-[#f36b3b] text-white"
      style={{ height: '38px' }}
      aria-label="Institution announcement"
    >
      <div className="flex h-full items-center">
        <div className="aiems-marquee-track text-sm font-semibold tracking-wide">
          {repeated.map((text, idx) => (
            <span key={idx} className="inline-flex items-center pr-16" aria-hidden={idx > 0}>
              {text}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

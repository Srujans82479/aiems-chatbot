import { DISCOVER_MORE_CARDS } from '@/homepage/homepageData';

export function DiscoverMoreSection() {
  return (
    <section aria-labelledby="discover-more-heading" className="bg-white pt-6 pb-14 sm:pb-16">
      <div className="mx-auto max-w-[1200px] px-4 sm:px-6">
        <div className="mb-10 text-center">
          <h2
            id="discover-more-heading"
            className="text-2xl font-bold uppercase tracking-wide text-[#181818] sm:text-[32px]"
          >
            Discover More
          </h2>
          <p className="mx-auto mt-2.5 max-w-2xl text-[14.5px] text-[#666666] sm:text-[15.5px]">
            Preparing students to make meaningful contributions to society as engaged citizens
            and leaders in a complex world
          </p>
        </div>

        <div className="grid grid-cols-1 gap-0.5 sm:grid-cols-2 lg:grid-cols-3">
          {DISCOVER_MORE_CARDS.map((card) => (
            <a
              key={card.title}
              href={card.href}
              target="_blank"
              rel="noopener noreferrer"
              className="group relative flex h-[200px] w-full items-center justify-center overflow-hidden bg-[#192f59]"
            >
              <img
                src={card.image}
                alt={card.alt}
                className="absolute inset-0 h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div
                className="absolute inset-0 bg-black/30 transition-colors duration-300 group-hover:bg-black/50"
                aria-hidden="true"
              />
              <span className="relative z-10 px-4 text-center text-xl font-bold tracking-wide text-white drop-shadow-md">
                {card.title}
              </span>
            </a>
          ))}
        </div>
      </div>
    </section>
  );
}

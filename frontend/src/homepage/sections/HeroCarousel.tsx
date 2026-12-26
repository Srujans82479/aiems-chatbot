import { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { HERO_SLIDES } from '@/homepage/homepageData';
import { cn } from '@/lib/utils';

export function HeroCarousel() {
  const [activeIndex, setActiveIndex] = useState(0);
  const [isPaused, setIsPaused] = useState(false);

  const goNext = useCallback(() => {
    setActiveIndex((prev) => (prev + 1) % HERO_SLIDES.length);
  }, []);

  const goPrev = useCallback(() => {
    setActiveIndex((prev) => (prev - 1 + HERO_SLIDES.length) % HERO_SLIDES.length);
  }, []);

  useEffect(() => {
    if (isPaused) return;
    const timer = window.setInterval(goNext, 6000);
    return () => window.clearInterval(timer);
  }, [isPaused, goNext]);

  return (
    <section
      aria-label="AIEMS campus highlights carousel"
      className="relative w-full overflow-hidden bg-[#192f59]"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
    >
      <div className="relative h-[380px] w-full sm:h-[480px] lg:h-[580px] xl:h-[640px]">
        {HERO_SLIDES.map((slide, index) => {
          const isActive = index === activeIndex;
          return (
            <div
              key={slide.id}
              aria-hidden={!isActive}
              className={cn(
                'absolute inset-0 transition-opacity duration-700 ease-in-out',
                isActive ? 'z-10 opacity-100' : 'z-0 opacity-0 pointer-events-none',
              )}
            >
              <img
                src={slide.image}
                alt={slide.alt}
                className={cn(
                  'h-full w-full',
                  slide.isBannerGraphic ? 'object-contain bg-[#192f59]' : 'object-cover',
                )}
                style={{ objectPosition: slide.objectPosition ?? 'center center' }}
              />

              {/* Subtle gradient so overlaid headline bars stay readable */}
              {!slide.isBannerGraphic && (
                <div
                  className="absolute inset-0 bg-gradient-to-r from-[#142442]/35 via-transparent to-transparent"
                  aria-hidden="true"
                />
              )}

              {/* Official dark navy translucent rectangular headline blocks */}
              {(slide.eyebrow || slide.title || slide.ctaLabel) && (
                <div className="absolute inset-0 flex items-center">
                  <div className="mx-auto w-full max-w-[1320px] px-4 sm:px-6 lg:px-10">
                    <div className="flex max-w-full flex-col items-start gap-2.5 sm:gap-3">
                      {slide.eyebrow && (
                        <span className="inline-block bg-[#18243b]/90 px-4 py-1.5 text-lg font-semibold text-white shadow-md sm:px-5 sm:py-2 sm:text-2xl lg:text-[28px]">
                          {slide.eyebrow}
                        </span>
                      )}

                      {slide.title && (
                        <h1 className="inline-block max-w-full bg-[#18243b]/90 px-4 py-2.5 text-xl leading-snug font-bold tracking-tight text-white shadow-md sm:px-6 sm:py-3.5 sm:text-3xl md:text-4xl lg:text-[42px] xl:text-[46px]">
                          {slide.title}
                        </h1>
                      )}

                      {slide.ctaLabel && slide.ctaHref && (
                        <a
                          href={slide.ctaHref}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-2 inline-flex items-center bg-white px-6 py-3 text-sm font-semibold text-[#192f59] shadow-md transition-colors hover:bg-[#f36b3b] hover:text-white sm:mt-4 sm:px-8 sm:py-3.5 sm:text-[15px]"
                        >
                          {slide.ctaLabel}
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          );
        })}

        {/* Prev / Next arrows (hidden on small mobile to avoid overlapping headline text) */}
        <button
          type="button"
          onClick={goPrev}
          aria-label="Previous slide"
          className="absolute top-1/2 left-3 z-20 hidden h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-[#18243b]/65 text-white backdrop-blur-xs transition-colors hover:bg-[#18243b]/90 sm:left-5 sm:inline-flex"
        >
          <ChevronLeft className="h-5 w-5" />
        </button>
        <button
          type="button"
          onClick={goNext}
          aria-label="Next slide"
          className="absolute top-1/2 right-3 z-20 hidden h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-[#18243b]/65 text-white backdrop-blur-xs transition-colors hover:bg-[#18243b]/90 sm:right-5 sm:inline-flex"
        >
          <ChevronRight className="h-5 w-5" />
        </button>

        {/* Dot pagination matching Slider Revolution */}
        <div
          className="absolute bottom-4 left-1/2 z-20 flex -translate-x-1/2 items-center gap-2.5"
          role="tablist"
          aria-label="Slide selector"
        >
          {HERO_SLIDES.map((slide, index) => {
            const active = index === activeIndex;
            return (
              <button
                key={slide.id}
                type="button"
                role="tab"
                aria-selected={active}
                aria-label={`Go to slide ${index + 1}`}
                onClick={() => setActiveIndex(index)}
                className={cn(
                  'h-3 w-3 rounded-full border-2 border-white/80 transition-all',
                  active ? 'scale-110 bg-white' : 'bg-white/30 hover:bg-white/60',
                )}
              />
            );
          })}
        </div>
      </div>
    </section>
  );
}

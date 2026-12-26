import { Play } from 'lucide-react';
import { SITE_INFO } from '@/homepage/homepageData';

export function VideoTourSection() {
  return (
    <section aria-labelledby="video-tour-heading" className="bg-white py-6 sm:py-10">
      <div className="mx-auto max-w-[1150px] px-4 sm:px-6">
        <a
          href={SITE_INFO.videoTourUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="group relative flex h-[280px] w-full flex-col items-center justify-center overflow-hidden bg-black text-center sm:h-[340px]"
        >
          <img
            src="/assets/video-tour-bg.jpg"
            alt="AIEMS campus aerial view for 360 degree video tour"
            className="absolute inset-0 h-full w-full object-cover opacity-50 transition-transform duration-700 group-hover:scale-105"
          />
          <div className="relative z-10 flex flex-col items-center px-4">
            <span className="flex h-20 w-20 items-center justify-center rounded-full border-4 border-white/90 bg-white/15 text-white backdrop-blur-xs transition-transform duration-300 group-hover:scale-110 group-hover:bg-[#f36b3b]/90">
              <Play className="ml-1 h-9 w-9 fill-white" aria-hidden="true" />
            </span>
            <h2
              id="video-tour-heading"
              className="mt-5 text-2xl font-bold tracking-wide text-white drop-shadow-md sm:text-3xl"
            >
              Video Tour in AIEMS
            </h2>
          </div>
        </a>
      </div>
    </section>
  );
}

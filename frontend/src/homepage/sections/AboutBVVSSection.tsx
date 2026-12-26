import { BVVS_PARAGRAPHS } from '@/homepage/homepageData';

export function AboutBVVSSection() {
  return (
    <section
      aria-labelledby="bvvs-heading"
      className="relative w-full overflow-hidden bg-[#1e2d47] py-16 text-white sm:py-20"
    >
      <img
        src="/assets/about-bg.jpg"
        alt=""
        aria-hidden="true"
        className="absolute inset-0 h-full w-full object-cover opacity-35"
      />
      <div
        className="absolute inset-0 bg-[#1e2c44]/72"
        aria-hidden="true"
      />

      <div className="relative z-10 mx-auto max-w-[1260px] px-5 sm:px-8">
        <div className="grid grid-cols-1 items-start gap-10 md:grid-cols-12 md:gap-8">
          {/* Left 1/3: BVVS Crest + green label */}
          <div className="flex flex-col items-center md:col-span-4 md:items-center md:pt-4">
            <div className="overflow-hidden bg-white p-1.5 shadow-lg">
              <img
                src="/assets/bvvs-crest.jpg"
                alt="Basaveshwara Veerashaiva Vidya Vardhak Sangha (BVVS) crest"
                className="h-auto w-[210px] object-contain sm:w-[240px]"
              />
            </div>
            <h2
              id="bvvs-heading"
              className="mt-5 text-2xl font-bold tracking-wide text-[#51be78]"
            >
              BVVS
            </h2>
          </div>

          {/* Right 2/3: 4 official paragraphs */}
          <div className="space-y-5 text-[15px] leading-[1.78] text-white/95 sm:text-[16px] md:col-span-8">
            {BVVS_PARAGRAPHS.map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

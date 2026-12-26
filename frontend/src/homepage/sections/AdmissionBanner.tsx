import { SITE_INFO } from '@/homepage/homepageData';

export function AdmissionBanner() {
  return (
    <section
      aria-label="Careers360 rating and admissions"
      className="mx-auto w-full max-w-[1320px] px-0 sm:px-4 lg:px-6"
    >
      <div className="grid grid-cols-1 overflow-hidden shadow-sm lg:grid-cols-2">
        {/* Left: Careers360 AA+ 2026 certificate */}
        <div className="flex items-center justify-center bg-[#fcfaf4] p-2 sm:p-4">
          <img
            src="/assets/careers360-cert.jpg"
            alt="Careers360 India's Best Engineering Institutes 2026 — Amruta Institute of Engineering and Management Sciences rated AA+"
            className="h-auto w-full object-contain"
          />
        </div>

        {/* Right: Apply for Admission dark navy card with faint campus backdrop */}
        <div className="relative flex min-h-[340px] flex-col justify-center overflow-hidden bg-[#2e3c57] px-7 py-12 text-white sm:px-12 lg:px-14">
          <img
            src="/assets/academic-block.jpg"
            alt=""
            aria-hidden="true"
            className="absolute inset-0 h-full w-full object-cover opacity-15"
          />
          <div className="relative z-10 max-w-lg">
            <h2 className="text-3xl font-bold tracking-tight text-white sm:text-[38px] sm:leading-tight">
              Apply for Admission
            </h2>
            <p className="mt-2.5 text-base font-medium text-[#51be78] sm:text-lg">
              2026-2027 applications are now open
            </p>
            <p className="mt-5 text-[15px] leading-relaxed text-[#c1d3ff]">
              We don’t just give students an education and experiences that set them up for
              success in a career. We help them succeed in their career—to discover a field
              they’re passionate about and dare to lead it.
            </p>
            <div className="mt-8 flex justify-start sm:justify-center lg:justify-center">
              <a
                href={SITE_INFO.admissionPortalUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center justify-center bg-[#45b86a] px-9 py-3.5 text-[15px] font-semibold text-white shadow-sm transition-colors hover:bg-[#369e57]"
              >
                Apply Now
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

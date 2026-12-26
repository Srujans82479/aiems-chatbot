import { useEffect, useState } from 'react';
import { Calculator, ExternalLink, X } from 'lucide-react';
import { fetchCutoffs, type CutoffDataset } from '@/chatbot/chatApi';
import { cn } from '@/lib/utils';

// Lightweight offline fallback used only if backend is unreachable
const FALLBACK_CUTOFFS: Record<'2025' | '2026', CutoffDataset> = {
  '2025': {
    label: '2025 Final (GM)',
    rows: [
      { branch: 'CSE', closingRank: 228555 },
      { branch: 'AI & ML', closingRank: 260927 },
      { branch: 'ISE', closingRank: 213400 },
      { branch: 'ECE', closingRank: 241429 },
      { branch: 'Mechanical', closingRank: 144054, note: 'R1 only' },
      { branch: 'Civil', closingRank: 141360, note: 'R1 only' },
    ],
  },
  '2026': {
    label: '2026 Prov. R2 (GM)',
    rows: [
      { branch: 'CSE', closingRank: 146117 },
      { branch: 'AI & ML', closingRank: 129645 },
      { branch: 'ISE', closingRank: null, note: 'Not listed' },
      { branch: 'ECE', closingRank: 181665 },
      { branch: 'Mechanical', closingRank: 258028 },
      { branch: 'Civil', closingRank: 273184 },
    ],
  },
};

function formatINR(num: number): string {
  return num.toLocaleString('en-IN');
}

interface RankCheckerCardProps {
  onClose?: () => void;
}

export function RankCheckerCard({ onClose }: RankCheckerCardProps) {
  const [year, setYear] = useState<'2025' | '2026'>('2025');
  const [rankInput, setRankInput] = useState('');
  const [cutoffs, setCutoffs] = useState<Record<'2025' | '2026', CutoffDataset>>(FALLBACK_CUTOFFS);
  const [sourceUrl, setSourceUrl] = useState('https://cetonline.karnataka.gov.in/kea/');
  const [collegeCode, setCollegeCode] = useState('E168');

  useEffect(() => {
    let active = true;
    void fetchCutoffs()
      .then((data) => {
        if (!active) return;
        if (data.years?.['2025'] && data.years?.['2026']) {
          setCutoffs(data.years);
          setCollegeCode(data.college_code || 'E168');
          setSourceUrl(data.source_url || 'https://cetonline.karnataka.gov.in/kea/');
        }
      })
      .catch(() => {
        // Keep offline fallback silently so the checker still works during outages
      });
    return () => {
      active = false;
    };
  }, []);

  const parsedRank = Number(rankInput.replace(/[^0-9]/g, ''));
  const hasValidRank = Number.isFinite(parsedRank) && parsedRank > 0;
  const dataset = cutoffs[year];

  return (
    <div className="rounded-[6px] border border-[#d7dce4] bg-white p-3.5">
      <div className="flex items-center justify-between gap-2 border-b border-[#eceef2] pb-2">
        <div className="flex items-center gap-1.5">
          <Calculator className="h-3.5 w-3.5 text-[#192f59]" strokeWidth={1.6} aria-hidden="true" />
          <h3
            className="text-[13px] font-semibold tracking-[-0.01em] text-[#192f59]"
            style={{ fontFamily: 'var(--font-aura-serif)' }}
          >
            KCET Rank Checker{' '}
            <span
              className="text-[11px] font-normal text-[#647084]"
              style={{ fontFamily: 'var(--font-aura-sans)' }}
            >
              · Code {collegeCode}
            </span>
          </h3>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close KCET rank checker"
            className="rounded-[4px] p-1 text-[#7b8597] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
          >
            <X className="h-3.5 w-3.5" strokeWidth={1.6} />
          </button>
        )}
      </div>

      <div className="mt-2.5 flex items-center gap-2">
        <input
          type="text"
          inputMode="numeric"
          pattern="[0-9]*"
          maxLength={7}
          value={rankInput}
          onChange={(e) => setRankInput(e.target.value.replace(/\D/g, ''))}
          placeholder="Enter KCET rank (e.g. 180000)"
          aria-label="Enter KCET rank"
          className="h-8.5 flex-1 rounded-[4px] border border-[#cfd5df] bg-[#faf9f7] px-2.5 text-[12px] text-[#1c2533] tabular-nums placeholder:text-[#8c95a6] focus:border-[#192f59] focus:bg-white focus:outline-none"
        />
        <div className="flex overflow-hidden rounded-[4px] border border-[#cfd5df] bg-[#f4f5f7] text-[10.5px]">
          {(['2025', '2026'] as const).map((y) => (
            <button
              key={y}
              type="button"
              onClick={() => setYear(y)}
              className={cn(
                'px-2.5 py-1.5 font-medium tabular-nums transition-colors',
                year === y
                  ? 'bg-[#192f59] text-white'
                  : 'text-[#4c5769] hover:text-[#192f59]',
              )}
            >
              {y}
            </button>
          ))}
        </div>
      </div>

      <p className="mt-2 text-[10.5px] text-[#647084]">
        Published closing ranks · <span className="font-medium text-[#3b4557]">{dataset.label}</span>
      </p>

      <div className="mt-2 grid grid-cols-2 gap-1.5">
        {dataset.rows.map((row) => {
          let statusLabel = row.note ?? '—';
          let tone = 'border-[#e4e7ed] bg-[#faf9f7] text-[#596273]';

          if (row.closingRank !== null && hasValidRank) {
            if (parsedRank <= row.closingRank) {
              statusLabel = 'Within reach';
              tone = 'border-[#b9dec5] bg-[#eef7f1] text-[#1b5e36]';
            } else if (parsedRank <= row.closingRank * 1.15) {
              statusLabel = 'Close';
              tone = 'border-[#e8d1a2] bg-[#fcf6ea] text-[#7c4d0f]';
            } else {
              statusLabel = 'Above cutoff';
              tone = 'border-[#e4e7ed] bg-[#f6f7f9] text-[#5f697a]';
            }
          }

          return (
            <div
              key={row.branch}
              className={cn('rounded-[4px] border px-2.5 py-1.5 text-[11px]', tone)}
            >
              <div className="flex items-center justify-between gap-1">
                <span className="font-medium text-[#192f59]">{row.branch}</span>
                <span className="font-medium tabular-nums">
                  {row.closingRank !== null ? formatINR(row.closingRank) : 'N/A'}
                </span>
              </div>
              <div className="mt-0.5 text-[10px] opacity-90">
                {statusLabel}
                {hasValidRank && row.note && row.closingRank !== null ? ` · ${row.note}` : ''}
              </div>
            </div>
          );
        })}
      </div>

      <a
        href={sourceUrl}
        target="_blank"
        rel="noopener noreferrer"
        className="mt-2.5 inline-flex items-center gap-1 text-[10.5px] font-medium text-[#192f59] underline decoration-[#192f59]/25 underline-offset-2 transition-colors hover:text-[#c94e22] hover:decoration-[#c94e22]"
      >
        Verify official cutoffs on KEA <ExternalLink className="h-2.5 w-2.5" strokeWidth={1.7} />
      </a>
    </div>
  );
}

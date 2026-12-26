import { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, ExternalLink } from 'lucide-react';
import type { ChatSource } from '@/chatbot/types';

interface ChatSourcesProps {
  sources: ChatSource[];
}

export function ChatSources({ sources }: ChatSourcesProps) {
  const [expanded, setExpanded] = useState(false);

  // Deduplicate so normal users see each official page once instead of repeated internal passages
  const uniqueSources = sources.filter((src, idx, list) => {
    const key = (src.source_url || src.title).toLowerCase();
    return list.findIndex((s) => (s.source_url || s.title).toLowerCase() === key) === idx;
  });

  if (!uniqueSources.length) return null;

  return (
    <div className="mt-2.5 border-t border-[#eceef2] pt-2">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between text-left text-[11px] font-medium tracking-[0.01em] text-[#4c5769] transition-colors hover:text-[#192f59]"
        aria-expanded={expanded}
      >
        <span className="inline-flex items-center gap-1.5">
          <BookOpen className="h-3 w-3 text-[#2f855a]" strokeWidth={1.7} aria-hidden="true" />
          <span>{uniqueSources.length === 1 ? 'Source' : 'Sources'}</span>
        </span>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5 text-[#8a94a6]" strokeWidth={1.6} aria-hidden="true" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 text-[#8a94a6]" strokeWidth={1.6} aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <ul className="mt-2 space-y-1">
          {uniqueSources.map((src, idx) => (
            <li
              key={`${src.source_url || src.title}-${idx}`}
              className="flex items-center justify-between gap-2 rounded-[4px] border border-[#e2e5ec] bg-[#faf9f7] px-2.5 py-1.5 text-[11px]"
            >
              <span className="truncate font-normal text-[#2b3648]">{src.title}</span>
              {src.source_url && (
                <a
                  href={src.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex shrink-0 items-center gap-1 font-medium text-[#192f59] underline decoration-[#192f59]/25 underline-offset-2 transition-colors hover:text-[#c94e22] hover:decoration-[#c94e22]"
                >
                  Official page <ExternalLink className="h-2.5 w-2.5" strokeWidth={1.7} />
                </a>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

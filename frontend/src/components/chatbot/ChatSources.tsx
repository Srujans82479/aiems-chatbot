import { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, ExternalLink } from 'lucide-react';
import type { ChatSource } from '@/types';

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
    <div className="mt-2.5 border-t border-slate-200/80 pt-2">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between text-left text-[11px] font-semibold text-[#192f59] transition-colors hover:text-[#f36b3b]"
        aria-expanded={expanded}
      >
        <span className="inline-flex items-center gap-1.5">
          <BookOpen className="h-3.5 w-3.5 text-[#3db166]" aria-hidden="true" />
          <span>{uniqueSources.length === 1 ? 'Source' : 'Sources'}</span>
        </span>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <ul className="mt-2 space-y-1.5">
          {uniqueSources.map((src, idx) => (
            <li
              key={`${src.source_url || src.title}-${idx}`}
              className="flex items-center justify-between gap-2 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px]"
            >
              <span className="truncate font-medium text-[#192f59]">{src.title}</span>
              {src.source_url && (
                <a
                  href={src.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex shrink-0 items-center gap-0.5 font-semibold text-[#192f59] hover:text-[#f36b3b]"
                >
                  Official page <ExternalLink className="h-2.5 w-2.5" />
                </a>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

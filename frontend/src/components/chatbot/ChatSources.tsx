import { useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, ExternalLink } from 'lucide-react';
import type { ChatSource } from '@/types';

interface ChatSourcesProps {
  sources: ChatSource[];
}

export function ChatSources({ sources }: ChatSourcesProps) {
  const [expanded, setExpanded] = useState(false);

  if (!sources.length) return null;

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
          <span>
            {sources.length} Verified {sources.length === 1 ? 'Source' : 'Sources'}
          </span>
        </span>
        {expanded ? (
          <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
        )}
      </button>

      {expanded && (
        <ul className="mt-2 space-y-2">
          {sources.map((src, idx) => (
            <li
              key={`${src.source_file}-${idx}`}
              className="rounded-md border border-slate-200 bg-slate-50 p-2 text-[11px]"
            >
              <div className="flex items-start justify-between gap-2">
                <span className="font-semibold text-[#192f59]">{src.title}</span>
                <span className="shrink-0 rounded bg-[#3db166]/15 px-1.5 py-0.5 text-[10px] font-semibold text-[#0f6b32]">
                  {Math.round(src.score * 100)}%
                </span>
              </div>
              <p className="mt-1 line-clamp-3 leading-relaxed text-slate-600">{src.excerpt}</p>
              <div className="mt-1.5 flex items-center justify-between gap-2 text-[10px] text-slate-500">
                <span className="truncate">{src.source_file}</span>
                {src.source_url && (
                  <a
                    href={src.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex shrink-0 items-center gap-0.5 font-medium text-[#192f59] hover:text-[#f36b3b]"
                  >
                    Official <ExternalLink className="h-2.5 w-2.5" />
                  </a>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

import { ArrowUpRight } from 'lucide-react';
import { CHATBOT_SUGGESTED_QUESTIONS } from '@/chatbot/starterPrompts';

interface SuggestedQuestionsProps {
  onSelect: (question: string) => void;
  disabled?: boolean;
}

export function SuggestedQuestions({ onSelect, disabled }: SuggestedQuestionsProps) {
  return (
    <div className="space-y-2">
      <p className="text-[10px] font-medium uppercase tracking-[0.11em] text-[#647084]">
        Suggested questions
      </p>
      <div className="divide-y divide-[#e6e8ee] overflow-hidden rounded-[6px] border border-[#dce0e7] bg-white">
        {CHATBOT_SUGGESTED_QUESTIONS.map((question) => (
          <button
            key={question}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(question)}
            className="group flex w-full items-center justify-between gap-2.5 px-3 py-2 text-left text-[12px] leading-[1.4] font-normal text-[#1d2b44] transition-colors hover:bg-[#f6f5f2] hover:text-[#192f59] disabled:opacity-50"
          >
            <span className="min-w-0 flex-1">{question}</span>
            <ArrowUpRight
              className="h-3.5 w-3.5 shrink-0 text-[#9aa3b2] transition-colors group-hover:text-[#d95b2b]"
              strokeWidth={1.6}
              aria-hidden="true"
            />
          </button>
        ))}
      </div>
    </div>
  );
}

import { Sparkles } from 'lucide-react';
import { CHATBOT_SUGGESTED_QUESTIONS } from '@/data/homepageData';

interface SuggestedQuestionsProps {
  onSelect: (question: string) => void;
  disabled?: boolean;
}

export function SuggestedQuestions({ onSelect, disabled }: SuggestedQuestionsProps) {
  return (
    <div className="space-y-2">
      <p className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
        <Sparkles className="h-3.5 w-3.5 text-[#f36b3b]" aria-hidden="true" />
        <span>Suggested questions</span>
      </p>
      <div className="flex flex-wrap gap-1.5">
        {CHATBOT_SUGGESTED_QUESTIONS.map((question) => (
          <button
            key={question}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(question)}
            className="rounded-full border border-[#192f59]/15 bg-white px-3 py-1.5 text-left text-[11.5px] font-medium text-[#192f59] shadow-2xs transition-colors hover:border-[#f36b3b] hover:bg-[#f36b3b]/8 hover:text-[#142442] disabled:opacity-50"
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  );
}

import { Bot, ThumbsDown, ThumbsUp, User } from 'lucide-react';
import type { ChatMessage } from '@/types';
import { ChatSources } from '@/components/chatbot/ChatSources';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';

interface ChatMessageItemProps {
  message: ChatMessage;
  onFeedback: (messageId: string, rating: 'up' | 'down') => void;
}

/**
 * Renders lightweight safe formatting (bold **text**, bullets, line breaks)
 * without dangerouslySetInnerHTML so user/RAG content stays XSS-safe.
 */
function renderInlineBold(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-[#192f59]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <span key={i}>{part}</span>;
  });
}

function FormattedMessage({ content }: { content: string }) {
  const lines = content.split('\n');
  return (
    <div className="space-y-1.5 text-[13px] leading-relaxed">
      {lines.map((line, index) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={index} className="h-1" />;
        if (trimmed.startsWith('- ') || trimmed.startsWith('• ')) {
          return (
            <div key={index} className="flex items-start gap-2 pl-1">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#3db166]" />
              <span>{renderInlineBold(trimmed.slice(2))}</span>
            </div>
          );
        }
        return <p key={index}>{renderInlineBold(trimmed)}</p>;
      })}
    </div>
  );
}

export function ChatMessageItem({ message, onFeedback }: ChatMessageItemProps) {
  const isUser = message.role === 'user';

  return (
    <div className={cn('flex gap-2.5', isUser ? 'justify-end' : 'justify-start')}>
      {!isUser && (
        <div
          className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#192f59] text-white shadow-xs"
          aria-hidden="true"
        >
          <Bot className="h-4 w-4" />
        </div>
      )}

      <div
        className={cn(
          'max-w-[84%] rounded-2xl px-3.5 py-2.5 shadow-xs',
          isUser
            ? 'rounded-tr-sm bg-[#192f59] text-white'
            : message.isError
              ? 'rounded-tl-sm border border-red-200 bg-red-50 text-red-900'
              : 'rounded-tl-sm border border-slate-200 bg-white text-slate-800',
        )}
      >
        {isUser ? (
          <p className="text-[13px] leading-relaxed whitespace-pre-wrap">{message.content}</p>
        ) : (
          <>
            <FormattedMessage content={message.content} />

            {message.mode && message.content && (
              <div className="mt-2 flex items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge
                    variant={
                      message.mode === 'llm'
                        ? 'default'
                        : message.mode === 'retrieval_only'
                          ? 'green'
                          : 'orange'
                    }
                    className="px-2 py-0 text-[10px]"
                  >
                    {message.mode === 'llm'
                      ? 'LLM + RAG'
                      : message.mode === 'retrieval_only'
                        ? 'RAG Retrieval'
                        : 'Limited Info'}
                  </Badge>
                </div>

                {message.interactionId != null && (
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => onFeedback(message.id, 'up')}
                      aria-label="Helpful response"
                      aria-pressed={message.feedback === 'up'}
                      className={cn(
                        'rounded p-1 transition-colors',
                        message.feedback === 'up'
                          ? 'bg-[#3db166]/15 text-[#0f6b32]'
                          : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700',
                      )}
                    >
                      <ThumbsUp className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onFeedback(message.id, 'down')}
                      aria-label="Not helpful"
                      aria-pressed={message.feedback === 'down'}
                      className={cn(
                        'rounded p-1 transition-colors',
                        message.feedback === 'down'
                          ? 'bg-red-100 text-red-700'
                          : 'text-slate-400 hover:bg-slate-100 hover:text-slate-700',
                      )}
                    >
                      <ThumbsDown className="h-3 w-3" />
                    </button>
                  </div>
                )}
              </div>
            )}

            {message.sources && message.sources.length > 0 && (
              <ChatSources sources={message.sources} />
            )}
          </>
        )}
      </div>

      {isUser && (
        <div
          className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#f36b3b]/15 text-[#f36b3b]"
          aria-hidden="true"
        >
          <User className="h-4 w-4" />
        </div>
      )}
    </div>
  );
}

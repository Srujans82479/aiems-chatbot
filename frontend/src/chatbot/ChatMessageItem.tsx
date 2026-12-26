import { useState, type ReactNode } from 'react';
import {
  Check,
  Copy,
  Mail,
  Phone,
  RotateCcw,
  ThumbsDown,
  ThumbsUp,
  Volume2,
} from 'lucide-react';
import { BOT_CONFIG } from '@/chatbot/botConfig';
import type { ChatMessage } from '@/chatbot/types';
import { ChatSources } from '@/chatbot/ChatSources';
import { matchFacultyPhoto } from '@/chatbot/facultyPhotos';
import { cn } from '@/lib/utils';

const DISLIKE_REASONS = ['Wrong info', 'Outdated', "Didn't understand"] as const;
const ADMISSIONS_PHONE_HREF = BOT_CONFIG.admissionsPhoneHref;
const ADMISSIONS_EMAIL_HREF = BOT_CONFIG.admissionsEmailHref;

function formatMessageTime(iso: string): string {
  try {
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return '';
    return dt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  } catch {
    return '';
  }
}

interface ChatMessageItemProps {
  message: ChatMessage;
  onFeedback: (messageId: string, rating: 'up' | 'down', comment?: string) => void;
  onSpeak?: (text: string) => void;
  onRetry?: (messageId: string) => void;
  isStreaming?: boolean;
}

// Matches **bold**, *italic*, URLs, emails, or Indian phone numbers (+91 XXXXXXXXXX) safely
const INLINE_TOKEN_RE =
  /(\*\*[^*]+\*\*|\*[^*\n]+\*|https?:\/\/[^\s)>,]+|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|\+91[\s-]?\d{5}[\s-]?\d{5}|\+91[\s-]?\d{10})/g;

const KANNADA_RE = /[\u0C80-\u0CFF]/;

function hasKannadaScript(text: string): boolean {
  return KANNADA_RE.test(text);
}

function spaceMixedKannada(text: string): string {
  // Add gentle spacing where English acronyms/words touch Kannada directly (e.g. "MBAವಿಭಾಗಕ್ಕೆ" -> "MBA ವಿಭಾಗಕ್ಕೆ")
  return text
    .replace(/([A-Za-z]{2,})([\u0C80-\u0CFF])/g, '$1 $2')
    .replace(/([A-Za-z]\.)([\u0C80-\u0CFF])/g, '$1 $2')
    .replace(/([\u0C80-\u0CFF])([A-Za-z]{2,})/g, '$1 $2');
}

function renderFadedWords(text: string, keyPrefix: string, fadeWords: boolean): ReactNode {
  const spaced = hasKannadaScript(text) ? spaceMixedKannada(text) : text;
  if (!fadeWords) return spaced;
  const pieces = spaced.split(/(\s+)/);
  return pieces.map((piece, idx) => {
    if (!piece) return null;
    if (/^\s+$/.test(piece)) return <span key={`${keyPrefix}-s-${idx}`}>{piece}</span>;
    return (
      <span key={`${keyPrefix}-w-${idx}`} className="aura-word-fade">
        {piece}
      </span>
    );
  });
}

function renderRichText(text: string, keyPrefix = 't', fadeWords = false): ReactNode[] {
  const tokens = text.split(INLINE_TOKEN_RE);
  return tokens.map((part, idx) => {
    const key = `${keyPrefix}-${idx}`;
    if (!part) return null;

    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={key} className="font-semibold text-[#192f59]">
          {renderRichText(part.slice(2, -2), `${key}-b`, fadeWords)}
        </strong>
      );
    }

    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return (
        <em key={key} className="not-italic text-[#5e6879]">
          {renderFadedWords(part.slice(1, -1), `${key}-i`, fadeWords)}
        </em>
      );
    }

    if (part.startsWith('http://') || part.startsWith('https://')) {
      const cleanUrl = part.replace(/[.;:]+$/, '');
      const trailing = part.slice(cleanUrl.length);
      return (
        <span key={key}>
          <a
            href={cleanUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="break-words font-medium text-[#192f59] underline decoration-[#192f59]/30 underline-offset-2 transition-colors hover:text-[#c94e22] hover:decoration-[#c94e22]"
          >
            {cleanUrl}
          </a>
          {trailing}
        </span>
      );
    }

    if (/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(part)) {
      return (
        <a
          key={key}
          href={`mailto:${part}`}
          className="font-medium text-[#192f59] underline decoration-[#192f59]/30 underline-offset-2 transition-colors hover:text-[#c94e22] hover:decoration-[#c94e22]"
        >
          {part}
        </a>
      );
    }

    if (/^\+91[\s-]?\d/.test(part)) {
      const tel = part.replace(/[^\d+]/g, '');
      return (
        <a
          key={key}
          href={`tel:${tel}`}
          className="whitespace-nowrap font-medium text-[#192f59] tabular-nums underline decoration-[#192f59]/25 underline-offset-2 transition-colors hover:text-[#c94e22] hover:decoration-[#c94e22]"
        >
          {part}
        </a>
      );
    }

    return <span key={key}>{renderFadedWords(part, key, fadeWords)}</span>;
  });
}

function isHeadingLine(trimmed: string): boolean {
  if (/^\*\*[^*]+\*\*:?$/.test(trimmed)) return true;
  if (trimmed.endsWith(':') && trimmed.length <= 72 && !trimmed.includes('http')) return true;
  return false;
}

function FacultyAvatar({ src, name }: { src: string | null; name: string }) {
  const [failed, setFailed] = useState(false);
  const cleaned = name
    .replace(/^(dr|mr|mrs|ms|prof)\.\s*/i, '')
    .replace(/^(ಡಾ|ಪ್ರೊ)\.\s*/, '')
    .trim();
  const initials = cleaned
    .split(/[\s.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? '')
    .join('');

  if (!src || failed) {
    return (
      <span
        className="flex h-[34px] w-[34px] shrink-0 items-center justify-center rounded-full bg-[#eef0f4] text-[10.5px] font-semibold tracking-[0.02em] text-[#192f59] ring-1 ring-[#192f59]/10"
        aria-hidden="true"
      >
        {initials || '?'}
      </span>
    );
  }

  return (
    <img
      src={src}
      alt={name}
      loading="lazy"
      onError={() => setFailed(true)}
      className="h-[34px] w-[34px] shrink-0 rounded-full object-cover object-top ring-1 ring-[#192f59]/12"
    />
  );
}

/**
 * Editorial, scannable formatting with safe JSX links (zero dangerouslySetInnerHTML):
 * - Restrained section headers & natural vertical rhythm
 * - Clean hairline faculty directory rows with left-side portraits / initials
 * - Subtle bullet markers & clickable underlined contacts/URLs
 */
function stripDanglingMarkdown(line: string): string {
  // While streaming mid-word, hide an unmatched trailing ** or * so raw asterisks never flicker
  let out = line;
  const boldCount = (out.match(/\*\*/g) ?? []).length;
  if (boldCount % 2 === 1) {
    const idx = out.lastIndexOf('**');
    out = out.slice(0, idx) + out.slice(idx + 2);
  }
  const singleStarMatches = out.replace(/\*\*/g, '').match(/\*/g) ?? [];
  if (singleStarMatches.length % 2 === 1) {
    const idx = out.lastIndexOf('*');
    if (idx >= 0) out = out.slice(0, idx) + out.slice(idx + 1);
  }
  return out;
}

function FormattedMessage({
  content,
  showCursor = false,
}: {
  content: string;
  showCursor?: boolean;
}) {
  const lines = content.split('\n');
  const isKannada = hasKannadaScript(content);
  return (
    <div
      lang={isKannada ? 'kn' : undefined}
      className={cn(
        isKannada
          ? 'aura-kn space-y-1.5 text-[#162032]'
          : 'space-y-0.5 text-[13px] leading-[1.5] text-[#283141]',
      )}
    >
      {lines.map((rawLine, index) => {
        const line = showCursor ? stripDanglingMarkdown(rawLine) : rawLine;
        const trimmed = line.trim();
        const prevTrimmed = index > 0 ? lines[index - 1].trim() : '';
        if (!trimmed) {
          if (index === 0 || !prevTrimmed) return null;
          return <div key={index} className={isKannada ? 'h-1.5' : 'h-1'} aria-hidden="true" />;
        }

        if (trimmed.startsWith('- ') || trimmed.startsWith('• ')) {
          const itemText = trimmed.slice(2);
          const photo = matchFacultyPhoto(itemText);
          if (photo) {
            return (
              <div
                key={index}
                className={cn(
                  'flex items-center gap-2.5 border-b border-[#eceef2] last:border-b-0',
                  isKannada ? 'py-2' : 'py-1.5',
                )}
              >
                <FacultyAvatar src={photo.src} name={photo.name} />
                <span
                  className={cn(
                    'min-w-0 flex-1',
                    isKannada
                      ? 'text-[13.5px] leading-[1.68] font-medium text-[#162032]'
                      : 'text-[12.5px] leading-[1.42] text-[#283141]',
                  )}
                >
                  {renderRichText(itemText, `li-${index}`, showCursor)}
                </span>
              </div>
            );
          }
          return (
            <div key={index} className="flex items-start gap-2 pl-0.5">
              <span
                className={cn(
                  'h-[4px] w-[4px] shrink-0 rounded-full bg-[#2f855a]/85',
                  isKannada ? 'mt-[10.5px]' : 'mt-[7.5px]',
                )}
                aria-hidden="true"
              />
              <span className="min-w-0 flex-1">
                {renderRichText(itemText, `li-${index}`, showCursor)}
              </span>
            </div>
          );
        }

        if (isHeadingLine(trimmed)) {
          return (
            <p
              key={index}
              className={cn(
                isKannada
                  ? 'aura-kn-heading text-[#192f59]'
                  : 'text-[12.5px] font-semibold tracking-[-0.005em] text-[#192f59]',
                index > 0 && prevTrimmed && 'pt-1.5',
              )}
            >
              {renderRichText(trimmed, `h-${index}`, showCursor)}
            </p>
          );
        }

        return (
          <p
            key={index}
            className={cn(
              'max-w-[56ch]',
              isKannada ? 'text-[#162032]' : 'text-[#283141]',
            )}
          >
            {renderRichText(trimmed, `p-${index}`, showCursor)}
          </p>
        );
      })}
    </div>
  );
}

export function ChatMessageItem({
  message,
  onFeedback,
  onSpeak,
  onRetry,
  isStreaming = false,
}: ChatMessageItemProps) {
  const isUser = message.role === 'user';
  const [copied, setCopied] = useState(false);
  const [selectedReason, setSelectedReason] = useState<string | null>(null);
  const timeLabel = message.id !== 'welcome' ? formatMessageTime(message.timestamp) : '';

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard API may be unavailable in insecure contexts
    }
  };

  if (isUser) {
    const isUserKannada = hasKannadaScript(message.content);
    return (
      <div className="flex flex-col items-end pl-10">
        <div className="max-w-[85%] rounded-[6px] rounded-tr-[2px] bg-[#192f59] px-3.5 py-2 text-white">
          <p
            lang={isUserKannada ? 'kn' : undefined}
            className={cn(
              'whitespace-pre-wrap',
              isUserKannada
                ? 'aura-kn text-[13.5px] leading-[1.72] font-medium'
                : 'text-[13px] leading-[1.52] font-normal',
            )}
          >
            {message.content}
          </p>
        </div>
        {timeLabel && (
          <span className="mt-0.5 pr-0.5 text-[9.5px] tabular-nums text-[#949db0]">
            {timeLabel}
          </span>
        )}
      </div>
    );
  }

  const showQuickContact =
    !isStreaming && (message.isError || (message.grounded === false && message.id !== 'welcome'));

  return (
    <div className="aura-answer-in flex items-start gap-2.5">
      <div
        className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] bg-[#192f59] text-[12px] font-medium text-white"
        style={{ fontFamily: 'var(--font-aura-serif)' }}
        aria-hidden="true"
      >
        A
      </div>

      <div
        className={cn(
          'min-w-0 flex-1 max-w-[90%] rounded-[6px] rounded-tl-[2px] border px-3.5 py-3',
          message.isError
            ? 'border-[#e6c4c2] border-l-2 border-l-[#b83a34] bg-[#fdf5f4] text-[#7c2520]'
            : 'border-[#e2e5ec] border-l-2 border-l-[#192f59]/30 bg-white text-[#283141]',
        )}
      >
        <FormattedMessage content={message.content} showCursor={isStreaming} />

        {(message.isError || showQuickContact) && (
          <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-black/6 pt-2">
            {message.isError && onRetry && (
              <button
                type="button"
                onClick={() => onRetry(message.id)}
                className="inline-flex items-center gap-1 rounded-[4px] bg-[#192f59] px-2.5 py-1 text-[10.5px] font-medium text-white transition-colors hover:bg-[#142442]"
              >
                <RotateCcw className="h-3 w-3" strokeWidth={1.8} aria-hidden="true" />
                <span>Retry</span>
              </button>
            )}
            <a
              href={ADMISSIONS_PHONE_HREF}
              className="inline-flex items-center gap-1 rounded-[4px] border border-[#cfd5df] bg-white px-2 py-1 text-[10.5px] font-medium text-[#192f59] transition-colors hover:border-[#192f59] hover:bg-[#f4f6fa]"
            >
              <Phone className="h-3 w-3" strokeWidth={1.7} aria-hidden="true" />
              <span>Call Admissions</span>
            </a>
            <a
              href={ADMISSIONS_EMAIL_HREF}
              className="inline-flex items-center gap-1 rounded-[4px] border border-[#cfd5df] bg-white px-2 py-1 text-[10.5px] font-medium text-[#192f59] transition-colors hover:border-[#192f59] hover:bg-[#f4f6fa]"
            >
              <Mail className="h-3 w-3" strokeWidth={1.7} aria-hidden="true" />
              <span>Email</span>
            </a>
          </div>
        )}

        {!isStreaming && message.interactionId != null && message.content && (
          <div className="mt-2.5 border-t border-[#eceef2] pt-1.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[9.5px] tabular-nums text-[#949db0]">{timeLabel}</span>
              <div className="flex items-center gap-0.5">
                {onSpeak && (
                  <button
                    type="button"
                    onClick={() => onSpeak(message.content)}
                    aria-label="Read answer aloud"
                    title="Read aloud"
                    className="rounded-[4px] p-1.5 text-[#8a94a6] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
                  >
                    <Volume2 className="h-[13px] w-[13px]" strokeWidth={1.6} />
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => void handleCopy()}
                  aria-label={copied ? 'Answer copied' : 'Copy answer'}
                  title={copied ? 'Copied' : 'Copy answer'}
                  className={cn(
                    'rounded-[4px] p-1.5 transition-colors',
                    copied
                      ? 'bg-[#eef7f1] text-[#1b5e36]'
                      : 'text-[#8a94a6] hover:bg-[#f2f3f6] hover:text-[#192f59]',
                  )}
                >
                  {copied ? (
                    <Check className="h-[13px] w-[13px]" strokeWidth={1.8} />
                  ) : (
                    <Copy className="h-[13px] w-[13px]" strokeWidth={1.6} />
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedReason(null);
                    onFeedback(message.id, 'up');
                  }}
                  aria-label="Helpful response"
                  aria-pressed={message.feedback === 'up'}
                  className={cn(
                    'rounded-[4px] p-1.5 transition-colors',
                    message.feedback === 'up'
                      ? 'bg-[#eef7f1] text-[#1b5e36]'
                      : 'text-[#8a94a6] hover:bg-[#f2f3f6] hover:text-[#192f59]',
                  )}
                >
                  <ThumbsUp className="h-[13px] w-[13px]" strokeWidth={1.6} />
                </button>
                <button
                  type="button"
                  onClick={() => onFeedback(message.id, 'down')}
                  aria-label="Not helpful"
                  aria-pressed={message.feedback === 'down'}
                  className={cn(
                    'rounded-[4px] p-1.5 transition-colors',
                    message.feedback === 'down'
                      ? 'bg-[#fdf2f2] text-[#9b2c2c]'
                      : 'text-[#8a94a6] hover:bg-[#f2f3f6] hover:text-[#192f59]',
                  )}
                >
                  <ThumbsDown className="h-[13px] w-[13px]" strokeWidth={1.6} />
                </button>
              </div>
            </div>

            {message.feedback === 'down' && (
              <div
                className="mt-1.5 flex flex-wrap items-center gap-1"
                role="group"
                aria-label="Reason not helpful"
              >
                {selectedReason ? (
                  <span className="text-[10px] text-[#647084]">
                    Thanks — noted as &ldquo;{selectedReason}&rdquo;.
                  </span>
                ) : (
                  <>
                    <span className="mr-0.5 text-[10px] text-[#7b8597]">What went wrong?</span>
                    {DISLIKE_REASONS.map((reason) => (
                      <button
                        key={reason}
                        type="button"
                        onClick={() => {
                          setSelectedReason(reason);
                          onFeedback(message.id, 'down', reason);
                        }}
                        className="rounded-[3px] border border-[#e3c6c5] bg-[#fdf6f5] px-1.5 py-0.5 text-[9.5px] font-medium text-[#8a312c] transition-colors hover:border-[#b83a34] hover:bg-[#fae8e7]"
                      >
                        {reason}
                      </button>
                    ))}
                  </>
                )}
              </div>
            )}
          </div>
        )}

        {!isStreaming && message.sources && message.sources.length > 0 && (
          <ChatSources sources={message.sources} />
        )}
      </div>
    </div>
  );
}

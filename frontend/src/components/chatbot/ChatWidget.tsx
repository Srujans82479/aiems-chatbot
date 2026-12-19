import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  Lock,
  Maximize2,
  MessageSquareText,
  Minimize2,
  Send,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react';
import { AdminPanel } from '@/components/chatbot/AdminPanel';
import { ChatMessageItem } from '@/components/chatbot/ChatMessageItem';
import { SuggestedQuestions } from '@/components/chatbot/SuggestedQuestions';
import { Button } from '@/components/ui/button';
import { fetchHealth, streamChatMessage, submitFeedback } from '@/services/chatApi';
import type { ChatMessage, HealthResponse } from '@/types';
import { cn } from '@/lib/utils';

const STORAGE_KEY_MESSAGES = 'aiems_chat_messages_v1';
const STORAGE_KEY_SESSION = 'aiems_chat_session_v1';

function createSessionId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID();
  }
  return `session-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function getWelcomeMessage(): ChatMessage {
  return {
    id: 'welcome',
    role: 'assistant',
    content:
      "Namaste! I'm **AURA** (AIEMS Unified Retrieval Assistant).\n\nAsk me about courses, departments, admissions, placements, hostel, transport, library, campus location, or contact details — even with short forms or typos.\n\nEvery answer is grounded in verified AIEMS documents with source citations.",
    timestamp: new Date().toISOString(),
  };
}

function loadInitialMessages(): ChatMessage[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY_MESSAGES);
    if (!raw) return [getWelcomeMessage()];
    const parsed = JSON.parse(raw) as ChatMessage[];
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : [getWelcomeMessage()];
  } catch {
    return [getWelcomeMessage()];
  }
}

function loadSessionId(): string {
  try {
    const existing = window.localStorage.getItem(STORAGE_KEY_SESSION);
    if (existing) return existing;
    const id = createSessionId();
    window.localStorage.setItem(STORAGE_KEY_SESSION, id);
    return id;
  } catch {
    return createSessionId();
  }
}

export function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [viewMode, setViewMode] = useState<'chat' | 'admin'>('chat');
  const [messages, setMessages] = useState<ChatMessage[]>(loadInitialMessages);
  const [sessionId, setSessionId] = useState<string>(loadSessionId);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendOffline, setBackendOffline] = useState(false);

  const endRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY_MESSAGES, JSON.stringify(messages));
    } catch {
      // Ignore storage quota errors
    }
  }, [messages]);

  useEffect(() => {
    if (!isOpen) return;
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isOpen, isLoading]);

  useEffect(() => {
    if (!isOpen) return;
    inputRef.current?.focus();

    let cancelled = false;
    fetchHealth()
      .then((info) => {
        if (!cancelled) {
          setHealth(info);
          setBackendOffline(false);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setBackendOffline(true);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [isOpen]);

  const handleClear = () => {
    const freshSession = createSessionId();
    setSessionId(freshSession);
    setMessages([getWelcomeMessage()]);
    try {
      window.localStorage.setItem(STORAGE_KEY_SESSION, freshSession);
      window.localStorage.removeItem(STORAGE_KEY_MESSAGES);
    } catch {
      // Ignore
    }
  };

  const handleSend = async (questionText: string) => {
    const trimmed = questionText.trim();
    if (!trimmed || isLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: trimmed,
      timestamp: new Date().toISOString(),
    };

    const assistantMsgId = `assistant-${Date.now() + 1}`;
    const placeholderMsg: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
    };

    // Send recent conversation turns so AURA handles follow-ups ("intake?", "and mba?", "its phone?")
    const recentHistory = messages
      .filter((m) => m.id !== 'welcome' && !m.isError && m.content.trim().length > 0)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }));

    setMessages((prev) => [...prev, userMsg, placeholderMsg]);
    setInput('');
    setIsLoading(true);
    setBackendOffline(false);

    try {
      await streamChatMessage(
        trimmed,
        sessionId,
        {
          onMeta: (meta) => {
            setSessionId(meta.session_id);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId
                  ? {
                      ...m,
                      sources: meta.sources,
                      mode: meta.mode,
                      grounded: meta.grounded,
                      interactionId: meta.interaction_id,
                    }
                  : m,
              ),
            );
          },
          onToken: (token) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId ? { ...m, content: m.content + token } : m,
              ),
            );
          },
          onDone: () => {
            setIsLoading(false);
          },
        },
        recentHistory,
      );
    } catch (err) {
      const errorText =
        err instanceof Error
          ? err.message
          : 'Unable to reach the AIEMS RAG backend right now.';
      setBackendOffline(true);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? {
                ...m,
                content: `Sorry, AURA couldn't process that right now (${errorText}). Please make sure the FastAPI backend is running on port 8000, or visit https://aiems.edu.in/ directly.`,
                isError: true,
              }
            : m,
        ),
      );
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void handleSend(input);
  };

  const handleFeedback = (messageId: string, rating: 'up' | 'down') => {
    const target = messages.find((m) => m.id === messageId);
    if (!target || target.interactionId == null) return;

    setMessages((prev) =>
      prev.map((m) => (m.id === messageId ? { ...m, feedback: rating } : m)),
    );

    void submitFeedback(target.interactionId, rating).catch(() => {
      // Revert optimistically only if needed — keep quiet for smooth UX
    });
  };

  const showSuggestions = messages.length <= 1;

  return (
    <div className="fixed right-4 bottom-4 z-50 sm:right-5 sm:bottom-5">
      {/* Expandable AI Chatbot Panel */}
      {isOpen && (
        <section
          role="dialog"
          aria-label="AURA — AIEMS Unified Retrieval Assistant"
          aria-modal="false"
          className={cn(
            'aiems-chat-enter mb-3 flex flex-col overflow-hidden rounded-2xl border border-[#192f59]/15 bg-[#f7f9fc] shadow-2xl',
            isExpanded
              ? 'h-[min(82vh,700px)] w-[calc(100vw-2rem)] max-w-[540px]'
              : 'h-[min(74vh,575px)] w-[calc(100vw-2rem)] max-w-[395px]',
          )}
        >
          {/* Futuristic branded header */}
          <header className="relative overflow-hidden bg-gradient-to-r from-[#142442] via-[#192f59] to-[#264175] px-4 py-3.5 text-white">
            <div
              className="pointer-events-none absolute -top-8 -right-8 h-24 w-24 rounded-full bg-[#f36b3b]/20 blur-xl"
              aria-hidden="true"
            />
            <div className="relative flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white/12 ring-1 ring-white/25 backdrop-blur-xs">
                  <Sparkles className="h-4.5 w-4.5 text-[#f36b3b]" aria-hidden="true" />
                </div>
                <div>
                  <h2 className="text-[14px] leading-tight font-bold tracking-wide">
                    AURA <span className="text-[11px] font-medium text-[#c1d3ff]">· AIEMS RAG</span>
                  </h2>
                  <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-[#c1d3ff]">
                    <span
                      className={cn(
                        'inline-block h-2 w-2 rounded-full',
                        backendOffline ? 'bg-amber-400' : 'bg-[#51be78]',
                      )}
                      aria-hidden="true"
                    />
                    <span>
                      {backendOffline
                        ? 'Backend offline'
                        : health
                          ? health.llm_provider === 'retrieval_only'
                            ? `Verified RAG · ${health.indexed_chunks} chunks`
                            : `LLM + RAG · ${health.indexed_chunks} chunks`
                          : 'AIEMS Unified Retrieval Assistant'}
                    </span>
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() =>
                    setViewMode((prev) => (prev === 'admin' ? 'chat' : 'admin'))
                  }
                  aria-label={viewMode === 'admin' ? 'Return to chat' : 'Admin login'}
                  title={viewMode === 'admin' ? 'Return to chat' : 'Admin login (manage knowledge base)'}
                  className={cn(
                    'inline-flex h-7 w-7 items-center justify-center rounded-md transition-colors',
                    viewMode === 'admin'
                      ? 'bg-[#f36b3b] text-white'
                      : 'text-white/80 hover:bg-white/15 hover:text-white',
                  )}
                >
                  <Lock className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => setIsExpanded((prev) => !prev)}
                  aria-label={isExpanded ? 'Compact chat window' : 'Expand chat window'}
                  className="hidden h-7 w-7 items-center justify-center rounded-md text-white/80 transition-colors hover:bg-white/15 hover:text-white sm:inline-flex"
                >
                  {isExpanded ? (
                    <Minimize2 className="h-3.5 w-3.5" />
                  ) : (
                    <Maximize2 className="h-3.5 w-3.5" />
                  )}
                </button>
                {viewMode === 'chat' && (
                  <button
                    type="button"
                    onClick={handleClear}
                    aria-label="Clear conversation"
                    title="Clear conversation"
                    className="inline-flex h-7 w-7 items-center justify-center rounded-md text-white/80 transition-colors hover:bg-white/15 hover:text-white"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  aria-label="Close AURA assistant"
                  className="inline-flex h-7 w-7 items-center justify-center rounded-md text-white/80 transition-colors hover:bg-white/15 hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>
          </header>

          {viewMode === 'admin' ? (
            <AdminPanel
              onBackToChat={() => setViewMode('chat')}
              onKnowledgeUpdated={() => {
                void fetchHealth()
                  .then((info) => {
                    setHealth(info);
                    setBackendOffline(false);
                  })
                  .catch(() => {});
              }}
            />
          ) : (
            <>
          {/* Messages area */}
          <div
            className="flex-1 space-y-4 overflow-y-auto px-3.5 py-4"
            aria-live="polite"
            aria-atomic="false"
          >
            {messages.map((message) => {
              if (message.role === 'assistant' && !message.content && isLoading) {
                return (
                  <div key={message.id} className="flex items-center gap-2.5">
                    <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[#192f59] text-white">
                      <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                    </div>
                    <div
                      className="flex items-center gap-1 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-3 shadow-xs"
                      aria-label="Assistant is typing"
                    >
                      <span className="aiems-typing-dot h-2 w-2 rounded-full bg-[#192f59]" />
                      <span className="aiems-typing-dot h-2 w-2 rounded-full bg-[#192f59]" />
                      <span className="aiems-typing-dot h-2 w-2 rounded-full bg-[#192f59]" />
                    </div>
                  </div>
                );
              }
              return (
                <ChatMessageItem
                  key={message.id}
                  message={message}
                  onFeedback={handleFeedback}
                />
              );
            })}

            {showSuggestions && (
              <div className="pt-1">
                <SuggestedQuestions
                  onSelect={(q) => void handleSend(q)}
                  disabled={isLoading}
                />
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Input composer */}
          <form
            onSubmit={handleSubmit}
            className="border-t border-slate-200 bg-white px-3 py-2.5"
          >
            <div className="flex items-center gap-2">
              <input
                ref={inputRef}
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask AURA (typos & short forms ok)..."
                aria-label="Ask AURA a question about AIEMS"
                disabled={isLoading}
                maxLength={500}
                className="h-10 flex-1 rounded-xl border border-slate-200 bg-slate-50 px-3.5 text-[13px] text-slate-900 placeholder:text-slate-400 focus:border-[#192f59] focus:bg-white focus:outline-none disabled:opacity-60"
              />
              <Button
                type="submit"
                size="icon"
                variant="orange"
                disabled={isLoading || !input.trim()}
                aria-label="Send message"
                className="h-10 w-10 shrink-0 rounded-xl"
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>
            <p className="mt-1.5 text-center text-[10px] text-slate-400">
              AURA · Grounded in verified AIEMS sources · Verify official dates on aiems.edu.in
            </p>
          </form>
            </>
          )}
        </section>
      )}

      {/* Floating launcher button */}
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          aria-expanded={isOpen}
          aria-label={isOpen ? 'Close AURA Assistant' : 'Ask AURA — AIEMS AI Assistant'}
          className="group inline-flex h-13 items-center gap-2.5 rounded-full bg-gradient-to-r from-[#192f59] to-[#28457c] px-4 text-white shadow-xl ring-2 ring-white/80 transition-all hover:scale-105 hover:from-[#142442] hover:to-[#192f59] sm:px-5"
        >
          <span className="relative flex h-7 w-7 items-center justify-center rounded-full bg-[#f36b3b]">
            {isOpen ? (
              <X className="h-4 w-4 text-white" aria-hidden="true" />
            ) : (
              <MessageSquareText className="h-4 w-4 text-white" aria-hidden="true" />
            )}
            {!isOpen && (
              <span
                className="absolute -top-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-[#51be78] ring-2 ring-[#192f59]"
                aria-hidden="true"
              />
            )}
          </span>
          <span className="hidden text-[13px] font-semibold tracking-wide sm:inline">
            {isOpen ? 'Close AURA' : 'Ask AURA'}
          </span>
        </button>
      </div>
    </div>
  );
}

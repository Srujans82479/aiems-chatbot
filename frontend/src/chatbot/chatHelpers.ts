import { BOT_CONFIG } from '@/chatbot/botConfig';
import type { ChatMessage } from '@/chatbot/types';

export const LEGACY_STORAGE_KEY_MESSAGES = 'aiems_chat_messages_v1';
export const LEGACY_STORAGE_KEY_SESSION = 'aiems_chat_session_v1';

export const ADMISSION_TRIGGER_RE =
  /\b(admission|admissions|admsn|apply|enroll|enrol|join|fee|fees|shulka|cut\s*-?\s*off|rank|kcet|comedk|pgcet|kmat|dcet|eligib\w*|intake|seats?|quota|lateral\s+entry|scholarship|pravesha)\b|ಪ್ರವೇಶ|ಶುಲ್ಕ/i;

export const KCET_TRIGGER_RE =
  /\b(kcet|cutoff|cut\s*-?\s*off|rank|2\s*lakh|200000|2,00,000)\b/i;

export function createSessionId(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) {
    return crypto.randomUUID();
  }
  return `session-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

export function getWelcomeMessage(): ChatMessage {
  return {
    id: 'welcome',
    role: 'assistant',
    content: BOT_CONFIG.welcomeMessage,
    timestamp: new Date().toISOString(),
  };
}

export interface SpeechRecognitionEventLike {
  results: {
    [index: number]: { [index: number]: { transcript: string }; isFinal?: boolean };
    length: number;
  };
}

export interface SpeechRecognitionErrorEventLike {
  error?: string;
}

export interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: SpeechRecognitionErrorEventLike) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}

export type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

export function getSpeechRecognitionCtor(): SpeechRecognitionCtor | null {
  if (typeof window === 'undefined') return null;
  const w = window as unknown as {
    SpeechRecognition?: SpeechRecognitionCtor;
    webkitSpeechRecognition?: SpeechRecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export function stripForSpeech(text: string): string {
  return text
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/https?:\/\/\S+/g, '')
    .replace(/^\s*[-•*]\s+/gm, '')
    .replace(/\s+/g, ' ')
    .trim();
}

export function describeVoiceError(code?: string): string | null {
  switch (code) {
    case 'aborted':
      return null;
    case 'not-allowed':
    case 'service-not-allowed':
      return 'Microphone permission is blocked. Click the lock/site-info icon in the browser address bar and allow Microphone.';
    case 'no-speech':
      return 'No speech detected. Tap the mic and speak clearly.';
    case 'audio-capture':
      return 'No microphone was found on this device.';
    case 'network':
      return 'Browser speech service could not connect (needs internet in Chrome/Edge).';
    case 'language-not-supported':
      return 'This voice language is not supported by your browser. Try EN.';
    default:
      return 'Voice input stopped unexpectedly. Please try again or type your question.';
  }
}

export function buildTranscriptText(messages: ChatMessage[]): string {
  const lines: string[] = [
    `${BOT_CONFIG.name} — ${BOT_CONFIG.fullName}`,
    `Official site: ${BOT_CONFIG.websiteUrl}`,
    `Saved: ${new Date().toLocaleString()}`,
    '',
  ];
  for (const msg of messages) {
    if (msg.id === 'welcome') continue;
    const roleLabel = msg.role === 'user' ? 'You' : BOT_CONFIG.name;
    const time = (() => {
      try {
        const d = new Date(msg.timestamp);
        return Number.isNaN(d.getTime())
          ? ''
          : ` (${d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })})`;
      } catch {
        return '';
      }
    })();
    const cleanBody = msg.content.replace(/\*\*([^*]+)\*\*/g, '$1').replace(/\*([^*\n]+)\*/g, '$1');
    lines.push(`${roleLabel}${time}:`);
    lines.push(cleanBody);
    if (msg.sources && msg.sources.length > 0) {
      const urls = Array.from(
        new Set(msg.sources.map((s) => s.source_url).filter((u): u is string => Boolean(u))),
      );
      if (urls.length > 0) {
        lines.push(`Sources: ${urls.join(', ')}`);
      }
    }
    lines.push('');
  }
  return lines.join('\n');
}

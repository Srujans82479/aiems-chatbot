import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  ArrowUpRight,
  Calculator,
  Download,
  Lock,
  Mail,
  Maximize2,
  MessageSquare,
  Mic,
  MicOff,
  Minimize2,
  Phone,
  Send,
  Square,
  Trash2,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { AdminPanel } from '@/chatbot/AdminPanel';
import { AdmissionEnquiryCard } from '@/chatbot/AdmissionEnquiryCard';
import { ChatMessageItem } from '@/chatbot/ChatMessageItem';
import { RankCheckerCard } from '@/chatbot/RankCheckerCard';
import { SuggestedQuestions } from '@/chatbot/SuggestedQuestions';
import { Button } from '@/components/ui/button';
import {
  fetchHealth,
  streamChatMessage,
  submitFeedback,
  synthesizeSpeechBlob,
  transcribeAudioBlob,
  type ReplyLanguage,
} from '@/chatbot/chatApi';
import { BOT_CONFIG } from '@/chatbot/botConfig';
import {
  ADMISSION_TRIGGER_RE,
  KCET_TRIGGER_RE,
  LEGACY_STORAGE_KEY_MESSAGES,
  LEGACY_STORAGE_KEY_SESSION,
  buildTranscriptText,
  createSessionId,
  describeVoiceError,
  getSpeechRecognitionCtor,
  getWelcomeMessage,
  stripForSpeech,
  type SpeechRecognitionLike,
} from '@/chatbot/chatHelpers';
import type { ChatMessage } from '@/chatbot/types';
import { cn } from '@/lib/utils';

const AUTO_EXPAND_AFTER_QUESTIONS = 2;
const AUTO_MINIMIZE_IDLE_MS = 25_000;
const TARGET_VOICE_VOLUME = 0.5; // Cap spoken reply volume at 50%
const VOICE_FADE_IN_MS = 650;

export function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [isClosing, setIsClosing] = useState(false);
  const [isExpanded, setIsExpanded] = useState(false);
  const [viewMode, setViewMode] = useState<'chat' | 'admin'>('chat');
  // Chats live only in memory so refreshing the page always starts a fresh conversation
  const [messages, setMessages] = useState<ChatMessage[]>(() => [getWelcomeMessage()]);
  const [sessionId, setSessionId] = useState<string>(() => createSessionId());
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [backendOffline, setBackendOffline] = useState(false);
  const [showRankChecker, setShowRankChecker] = useState(false);
  const [chatEnded, setChatEnded] = useState(false);
  const [enquiryQuestion, setEnquiryQuestion] = useState<string | null>(null);
  const [enquiryDismissed, setEnquiryDismissed] = useState(false);
  const [enquirySubmitted, setEnquirySubmitted] = useState(false);
  const [replyLang, setReplyLang] = useState<ReplyLanguage>('auto');
  const [isListening, setIsListening] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [voiceReplyEnabled, setVoiceReplyEnabled] = useState(false);
  const [voiceNotice, setVoiceNotice] = useState<string | null>(null);
  const [showAutoTeaser, setShowAutoTeaser] = useState(false);
  const [isHoveringLauncher, setIsHoveringLauncher] = useState(false);
  const teaserDismissedRef = useRef(false);
  const closeTimerRef = useRef<number | null>(null);
  const idleTimerRef = useRef<number | null>(null);
  const userMinimizedRef = useRef(false);

  const dialogRef = useRef<HTMLElement | null>(null);
  const messagesContainerRef = useRef<HTMLDivElement | null>(null);
  const latestTurnRef = useRef<HTMLDivElement | null>(null);
  const latestAssistantRef = useRef<HTMLDivElement | null>(null);
  const lastScrolledIdRef = useRef<string | null>(null);
  const userScrolledUpRef = useRef(false);
  const lastScrollTopRef = useRef(0);
  const isProgrammaticScrollRef = useRef(false);
  const scrollGuardTimerRef = useRef<number | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const fadeTimerRef = useRef<number | null>(null);
  const speakRequestIdRef = useRef(0);
  const ttsPromiseCacheRef = useRef<Map<string, Promise<Blob | null>>>(new Map());
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const recordTimerRef = useRef<number | null>(null);
  const cancelTranscribeRef = useRef(false);
  const voiceTranscriptRef = useRef('');
  const voiceHadErrorRef = useRef(false);
  const msgSeqRef = useRef(0);
  const handleSendRef = useRef<(q: string) => Promise<void>>(async () => {});
  const closeChatRef = useRef<() => void>(() => {});

  // Clean up any previously persisted chats from older versions on page load
  useEffect(() => {
    try {
      window.localStorage.removeItem(LEGACY_STORAGE_KEY_MESSAGES);
      window.localStorage.removeItem(LEGACY_STORAGE_KEY_SESSION);
    } catch {
      // Ignore storage access errors
    }
  }, []);

  // Show a brief, unobtrusive teaser bubble 3s after arrival for exactly 5s
  useEffect(() => {
    if (isOpen || teaserDismissedRef.current) return;
    let hideTimer: number | undefined;
    const showTimer = window.setTimeout(() => {
      if (teaserDismissedRef.current) return;
      setShowAutoTeaser(true);
      hideTimer = window.setTimeout(() => {
        setShowAutoTeaser(false);
        teaserDismissedRef.current = true;
      }, 5000);
    }, 3000);

    return () => {
      window.clearTimeout(showTimer);
      if (hideTimer !== undefined) window.clearTimeout(hideTimer);
    };
  }, [isOpen]);

  // Smoothly focus on the top of the current question/answer (never jump past it to Related questions)
  const latestUserMsg = [...messages].reverse().find((m) => m.role === 'user');
  const latestFocusId = latestUserMsg?.id ?? messages[messages.length - 1]?.id ?? null;
  const lastMsg = messages[messages.length - 1];
  const latestAssistantId = lastMsg?.role === 'assistant' ? lastMsg.id : null;
  const latestAssistantLen = lastMsg?.role === 'assistant' ? lastMsg.content.length : 0;

  const followLatestAssistant = () => {
    const container = messagesContainerRef.current;
    const assistantEl = latestAssistantRef.current;
    if (!container || !assistantEl || userScrolledUpRef.current) return;
    const containerRect = container.getBoundingClientRect();
    const assistantRect = assistantEl.getBoundingClientRect();
    const assistantBottomInScroll =
      assistantRect.bottom - containerRect.top + container.scrollTop;
    const targetTop = Math.max(0, assistantBottomInScroll - container.clientHeight + 24);
    if (targetTop > container.scrollTop + 1) {
      isProgrammaticScrollRef.current = true;
      container.scrollTop = targetTop;
      lastScrollTopRef.current = container.scrollTop;
      if (scrollGuardTimerRef.current !== null) {
        window.clearTimeout(scrollGuardTimerRef.current);
      }
      scrollGuardTimerRef.current = window.setTimeout(() => {
        isProgrammaticScrollRef.current = false;
        scrollGuardTimerRef.current = null;
      }, 100);
    }
  };

  useEffect(() => {
    if (!isOpen || !latestFocusId || latestFocusId === 'welcome') return;
    if (lastScrolledIdRef.current === latestFocusId) return;
    lastScrolledIdRef.current = latestFocusId;
    userScrolledUpRef.current = false;
    const container = messagesContainerRef.current;
    const target = latestTurnRef.current;
    if (!container || !target) return;
    const targetTop = Math.max(0, target.offsetTop - 12);
    isProgrammaticScrollRef.current = true;
    if (typeof container.scrollTo === 'function') {
      container.scrollTo({ top: targetTop, behavior: 'smooth' });
    }
    if (scrollGuardTimerRef.current !== null) {
      window.clearTimeout(scrollGuardTimerRef.current);
    }
    scrollGuardTimerRef.current = window.setTimeout(() => {
      isProgrammaticScrollRef.current = false;
      scrollGuardTimerRef.current = null;
    }, 150);
  }, [latestFocusId, isOpen]);

  // Synchronously follow every new streamed token (never cancel pending frames!)
  // and stop strictly at the bottom edge of the reply (never jump to Related questions).
  useEffect(() => {
    if (!isOpen || !latestAssistantId || latestAssistantId === 'welcome') return;
    if (!isLoading && latestAssistantLen === 0) return;
    if (userScrolledUpRef.current) return;
    followLatestAssistant();
  }, [latestAssistantId, latestAssistantLen, isLoading, isOpen, isExpanded]);

  // Also observe the active reply element's real rendered height while streaming
  const hasAssistantText = latestAssistantLen > 0;
  useEffect(() => {
    if (!isOpen || !isLoading || !latestAssistantId || typeof ResizeObserver === 'undefined') {
      return;
    }
    const assistantEl = latestAssistantRef.current;
    if (!assistantEl) return;
    const observer = new ResizeObserver(() => {
      followLatestAssistant();
    });
    observer.observe(assistantEl);
    return () => observer.disconnect();
  }, [isOpen, isLoading, latestAssistantId, hasAssistantText]);

  const handleTranscriptScroll = () => {
    const container = messagesContainerRef.current;
    if (!container) return;
    const currTop = container.scrollTop;
    if (
      isLoading &&
      !isProgrammaticScrollRef.current &&
      currTop < lastScrollTopRef.current - 12
    ) {
      // User genuinely scrolled up while AURA was streaming — pause auto-following
      userScrolledUpRef.current = true;
    }
    lastScrollTopRef.current = currTop;
  };

  useEffect(() => {
    if (!isOpen) return;
    inputRef.current?.focus({ preventScroll: true });

    let cancelled = false;
    fetchHealth()
      .then(() => {
        if (!cancelled) {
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

  const stopSpeaking = () => {
    speakRequestIdRef.current += 1;
    if (fadeTimerRef.current !== null) {
      window.clearInterval(fadeTimerRef.current);
      fadeTimerRef.current = null;
    }
    try {
      window.speechSynthesis?.cancel();
    } catch {
      // Ignore unsupported speechSynthesis environments
    }
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
  };

  const speakWithBrowser = (clean: string) => {
    try {
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
        setVoiceNotice('Read-aloud is not supported in this browser.');
        return;
      }
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(clean);
      const hasKannada = /[\u0C80-\u0CFF]/.test(clean);
      const hasHindi = /[\u0900-\u097F]/.test(clean);
      utterance.lang = hasKannada ? 'kn-IN' : hasHindi ? 'hi-IN' : 'en-IN';
      utterance.rate = 1.0;
      utterance.volume = TARGET_VOICE_VOLUME;
      window.speechSynthesis.speak(utterance);
    } catch {
      // Ignore speechSynthesis errors gracefully
    }
  };

  const startFadeIn = (player: HTMLAudioElement) => {
    if (fadeTimerRef.current !== null) {
      window.clearInterval(fadeTimerRef.current);
      fadeTimerRef.current = null;
    }
    player.volume = 0;
    const startTime = Date.now();
    fadeTimerRef.current = window.setInterval(() => {
      const elapsed = Date.now() - startTime;
      const progress = Math.min(1, elapsed / VOICE_FADE_IN_MS);
      const eased = 1 - (1 - progress) * (1 - progress);
      player.volume = Math.min(TARGET_VOICE_VOLUME, eased * TARGET_VOICE_VOLUME);
      if (progress >= 1 && fadeTimerRef.current !== null) {
        window.clearInterval(fadeTimerRef.current);
        fadeTimerRef.current = null;
      }
    }, 30);
  };

  const splitFirstSentence = (clean: string): [string, string] => {
    if (clean.length <= 120) return [clean, ''];
    const match = clean.match(/^(.{25,140}?[.!?।])(?:\s+)(.+)$/);
    if (match && match[1] && match[2]) {
      return [match[1].trim(), match[2].trim()];
    }
    const commaIdx = clean.indexOf(', ', 45);
    if (commaIdx > 0 && commaIdx <= 130) {
      return [clean.slice(0, commaIdx + 1).trim(), clean.slice(commaIdx + 1).trim()];
    }
    return [clean, ''];
  };

  const playAudioBlob = (
    blob: Blob,
    reqId: number,
    fadeIn: boolean,
    onDone: () => void,
    onFail: () => void,
  ) => {
    if (reqId !== speakRequestIdRef.current) return;
    if (!blob || blob.size === 0 || typeof URL === 'undefined' || !('createObjectURL' in URL)) {
      onFail();
      return;
    }
    const url = URL.createObjectURL(blob);
    audioUrlRef.current = url;
    const player = new Audio(url);
    player.volume = fadeIn ? 0 : TARGET_VOICE_VOLUME;
    audioRef.current = player;
    player.onended = () => {
      if (audioUrlRef.current === url) {
        URL.revokeObjectURL(url);
        audioUrlRef.current = null;
      }
      if (audioRef.current === player) {
        audioRef.current = null;
      }
      if (reqId === speakRequestIdRef.current) onDone();
    };
    player.onerror = () => {
      stopSpeaking();
      onFail();
    };
    void player
      .play()
      .then(() => {
        if (reqId === speakRequestIdRef.current && fadeIn) {
          startFadeIn(player);
        }
      })
      .catch(() => {
        stopSpeaking();
        onFail();
      });
  };

  const fetchSpeechCached = (part: string): Promise<Blob | null> => {
    const cache = ttsPromiseCacheRef.current;
    const existing = cache.get(part);
    if (existing) return existing;

    const promise = synthesizeSpeechBlob(part).then((blob) => {
      if (!blob || blob.size === 0) {
        cache.delete(part);
      }
      return blob;
    });
    cache.set(part, promise);
    if (cache.size > 16) {
      const oldestKey = cache.keys().next().value;
      if (oldestKey !== undefined) cache.delete(oldestKey);
    }
    return promise;
  };

  const prefetchKannadaSpeech = (rawText: string) => {
    // Only pre-load Kannada/Hindi replies (free edge-tts) so ElevenLabs English quota is never wasted
    if (!/[\u0C80-\u0CFF]/.test(rawText)) return;
    const clean = stripForSpeech(rawText);
    if (!clean) return;
    const [firstPart, restPart] = splitFirstSentence(clean);
    void fetchSpeechCached(firstPart);
    if (restPart) void fetchSpeechCached(restPart);
  };

  const speakText = (rawText: string) => {
    const clean = stripForSpeech(rawText);
    if (!clean) return;
    stopSpeaking();
    const reqId = speakRequestIdRef.current;

    // Fetch (or reuse pre-loaded) first sentence & remainder in parallel for instant playback
    const [firstPart, restPart] = splitFirstSentence(clean);
    const firstPromise = fetchSpeechCached(firstPart);
    const restPromise = restPart ? fetchSpeechCached(restPart) : null;

    void firstPromise.then((firstBlob) => {
      if (reqId !== speakRequestIdRef.current) return;
      if (!firstBlob || firstBlob.size === 0) {
        speakWithBrowser(clean);
        return;
      }
      playAudioBlob(
        firstBlob,
        reqId,
        true,
        () => {
          if (!restPromise || reqId !== speakRequestIdRef.current) return;
          void restPromise.then((restBlob) => {
            if (reqId !== speakRequestIdRef.current) return;
            if (!restBlob || restBlob.size === 0) {
              speakWithBrowser(restPart);
              return;
            }
            playAudioBlob(restBlob, reqId, false, () => stopSpeaking(), () => speakWithBrowser(restPart));
          });
        },
        () => speakWithBrowser(clean),
      );
    });
  };

  const stopMediaRecording = (cancel = false) => {
    cancelTranscribeRef.current = cancel;
    if (recordTimerRef.current !== null) {
      window.clearTimeout(recordTimerRef.current);
      recordTimerRef.current = null;
    }
    const rec = mediaRecorderRef.current;
    if (rec && rec.state !== 'inactive') {
      rec.stop();
    } else if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
  };

  useEffect(() => {
    return () => {
      if (closeTimerRef.current !== null) {
        window.clearTimeout(closeTimerRef.current);
      }
      if (idleTimerRef.current !== null) {
        window.clearTimeout(idleTimerRef.current);
      }
      if (scrollGuardTimerRef.current !== null) {
        window.clearTimeout(scrollGuardTimerRef.current);
      }
      recognitionRef.current?.abort();
      stopMediaRecording(true);
      stopSpeaking();
    };
  }, []);

  const openChat = () => {
    if (closeTimerRef.current !== null) {
      window.clearTimeout(closeTimerRef.current);
      closeTimerRef.current = null;
    }
    setShowAutoTeaser(false);
    setIsHoveringLauncher(false);
    teaserDismissedRef.current = true;
    setIsClosing(false);
    setIsOpen(true);
  };

  const closeChat = () => {
    if (!isOpen || isClosing) return;
    recognitionRef.current?.stop();
    stopMediaRecording(true);
    stopSpeaking();
    setIsListening(false);
    setIsTranscribing(false);

    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReducedMotion) {
      setIsOpen(false);
      setIsClosing(false);
      return;
    }

    setIsClosing(true);
    if (closeTimerRef.current !== null) {
      window.clearTimeout(closeTimerRef.current);
    }
    closeTimerRef.current = window.setTimeout(() => {
      setIsOpen(false);
      setIsClosing(false);
      closeTimerRef.current = null;
    }, 220);
  };

  useEffect(() => {
    if (!isOpen) {
      recognitionRef.current?.stop();
      stopMediaRecording(true);
      stopSpeaking();
      setIsListening(false);
      setIsTranscribing(false);
    }
  }, [isOpen]);

  // After auto-expanding, smoothly return to compact view (never closing) after 25s of inactivity
  useEffect(() => {
    const clearIdleTimer = () => {
      if (idleTimerRef.current !== null) {
        window.clearTimeout(idleTimerRef.current);
        idleTimerRef.current = null;
      }
    };

    if (
      !isOpen ||
      isClosing ||
      !isExpanded ||
      viewMode === 'admin' ||
      isLoading ||
      isListening ||
      isTranscribing
    ) {
      clearIdleTimer();
      return;
    }

    const scheduleMinimize = () => {
      clearIdleTimer();
      idleTimerRef.current = window.setTimeout(() => {
        idleTimerRef.current = null;
        setIsExpanded(false);
      }, AUTO_MINIMIZE_IDLE_MS);
    };

    scheduleMinimize();
    const dialogEl = dialogRef.current;
    if (!dialogEl) return clearIdleTimer;

    const events: Array<keyof HTMLElementEventMap> = [
      'pointerdown',
      'keydown',
      'input',
      'wheel',
      'touchstart',
    ];
    events.forEach((ev) => dialogEl.addEventListener(ev, scheduleMinimize, { passive: true }));
    const scrollEl = messagesContainerRef.current;
    scrollEl?.addEventListener('scroll', scheduleMinimize, { passive: true });

    return () => {
      clearIdleTimer();
      events.forEach((ev) => dialogEl.removeEventListener(ev, scheduleMinimize));
      scrollEl?.removeEventListener('scroll', scheduleMinimize);
    };
  }, [
    isOpen,
    isClosing,
    isExpanded,
    viewMode,
    isLoading,
    isListening,
    isTranscribing,
    input,
    messages.length,
  ]);

  const handleClear = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    recognitionRef.current?.abort();
    stopMediaRecording(true);
    stopSpeaking();
    if (idleTimerRef.current !== null) {
      window.clearTimeout(idleTimerRef.current);
      idleTimerRef.current = null;
    }
    userMinimizedRef.current = false;
    setIsExpanded(false);
    voiceTranscriptRef.current = '';
    setIsListening(false);
    setIsTranscribing(false);
    setIsLoading(false);
    setShowRankChecker(false);
    setChatEnded(false);
    setEnquiryQuestion(null);
    setEnquiryDismissed(false);
    setEnquirySubmitted(false);
    lastScrolledIdRef.current = null;
    userScrolledUpRef.current = false;
    lastScrollTopRef.current = 0;
    setSessionId(createSessionId());
    setMessages([getWelcomeMessage()]);
  };

  const handleEndChat = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    recognitionRef.current?.abort();
    stopMediaRecording(true);
    stopSpeaking();
    voiceTranscriptRef.current = '';
    setIsListening(false);
    setIsTranscribing(false);
    setIsLoading(false);
    setShowRankChecker(false);
    setChatEnded(true);
    window.setTimeout(() => {
      const container = messagesContainerRef.current;
      if (container && typeof container.scrollTo === 'function') {
        container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
      }
    }, 60);
  };

  const handleStopStreaming = () => {
    abortRef.current?.abort();
    abortRef.current = null;
    stopSpeaking();
    setIsLoading(false);
  };

  const startLocalWhisperRecording = async (): Promise<boolean> => {
    if (
      typeof navigator === 'undefined' ||
      typeof navigator.mediaDevices?.getUserMedia !== 'function' ||
      typeof MediaRecorder === 'undefined'
    ) {
      return false;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          sampleRate: 16000,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      const preferredMime = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : MediaRecorder.isTypeSupported('audio/webm')
          ? 'audio/webm'
          : '';
      const recorder = preferredMime
        ? new MediaRecorder(stream, { mimeType: preferredMime })
        : new MediaRecorder(stream);

      audioChunksRef.current = [];
      cancelTranscribeRef.current = false;
      mediaStreamRef.current = stream;
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) {
          audioChunksRef.current.push(ev.data);
        }
      };

      recorder.onstop = () => {
        if (recordTimerRef.current !== null) {
          window.clearTimeout(recordTimerRef.current);
          recordTimerRef.current = null;
        }
        stream.getTracks().forEach((t) => t.stop());
        mediaStreamRef.current = null;
        mediaRecorderRef.current = null;
        setIsListening(false);

        const chunks = audioChunksRef.current;
        audioChunksRef.current = [];
        if (cancelTranscribeRef.current || chunks.length === 0) return;

        const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
        setIsTranscribing(true);
        setVoiceNotice('Converting speech to text locally...');

        void transcribeAudioBlob(blob, 'auto')
          .then(({ text }) => {
            setIsTranscribing(false);
            setVoiceNotice(null);
            if (!text) {
              setVoiceNotice('Could not hear speech clearly. Please tap the mic and try again.');
              window.setTimeout(() => setVoiceNotice(null), 4000);
              return;
            }
            setInput(text);
            setVoiceNotice('Heard your voice — check/edit if needed and tap Send.');
            window.setTimeout(() => setVoiceNotice(null), 5000);
            inputRef.current?.focus();
          })
          .catch((err) => {
            setIsTranscribing(false);
            const msg = err instanceof Error ? err.message : 'Voice transcription failed.';
            setVoiceNotice(msg);
            window.setTimeout(() => setVoiceNotice(null), 5000);
          });
      };

      recorder.start();
      setIsListening(true);
      setVoiceNotice('Listening... tap the mic again when you finish speaking.');
      // Safety cap: stop automatically after 15 seconds
      recordTimerRef.current = window.setTimeout(() => {
        stopMediaRecording(false);
      }, 15000);
      return true;
    } catch (err) {
      const name = err instanceof DOMException ? err.name : '';
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        setVoiceNotice(
          'Microphone permission is blocked. Allow Microphone in your browser address bar and try again.',
        );
        window.setTimeout(() => setVoiceNotice(null), 5000);
        return true;
      }
      if (name === 'NotFoundError') {
        setVoiceNotice('No microphone was found on this device.');
        window.setTimeout(() => setVoiceNotice(null), 4500);
        return true;
      }
      return false;
    }
  };

  const handleToggleVoice = () => {
    if (isTranscribing) return;

    if (isListening) {
      if (mediaRecorderRef.current) {
        stopMediaRecording(false);
      } else {
        recognitionRef.current?.stop();
        setIsListening(false);
      }
      return;
    }

    stopSpeaking();
    setVoiceNotice(null);
    voiceTranscriptRef.current = '';
    voiceHadErrorRef.current = false;
    setInput('');

    // Prefer local offline microphone recording -> FastAPI faster-whisper (works in ALL browsers!)
    if (
      typeof navigator !== 'undefined' &&
      typeof navigator.mediaDevices?.getUserMedia === 'function' &&
      typeof MediaRecorder !== 'undefined'
    ) {
      void startLocalWhisperRecording().then((handled) => {
        if (!handled) {
          setVoiceNotice('Microphone could not start. Please type your question.');
        }
      });
      return;
    }

    const Ctor = getSpeechRecognitionCtor();
    if (!Ctor) {
      setVoiceNotice('Voice input works in Chrome or Edge. Please type your question here.');
      window.setTimeout(() => setVoiceNotice(null), 4500);
      return;
    }

    const recognition = new Ctor();
    recognition.lang = 'en-IN';
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const parts: string[] = [];
      for (let i = 0; i < event.results.length; i += 1) {
        const chunk = event.results[i]?.[0]?.transcript?.trim();
        if (chunk) parts.push(chunk);
      }
      const joined = parts.join(' ').replace(/\s+/g, ' ').trim();
      voiceTranscriptRef.current = joined;
      setInput(joined);
    };

    recognition.onerror = (event) => {
      voiceHadErrorRef.current = true;
      setIsListening(false);
      const msg = describeVoiceError(event?.error);
      if (msg) {
        setVoiceNotice(msg);
        window.setTimeout(() => setVoiceNotice(null), 5000);
      }
    };

    recognition.onend = () => {
      setIsListening(false);
      const spoken = voiceTranscriptRef.current.trim();
      voiceTranscriptRef.current = '';
      if (spoken && !voiceHadErrorRef.current) {
        void handleSendRef.current(spoken);
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
      setIsListening(true);
    } catch {
      setIsListening(false);
      setVoiceNotice('Microphone could not start. Please allow mic access and try again.');
    }
  };

  const handleSend = async (questionText: string) => {
    const trimmed = questionText.trim();
    if (!trimmed || isLoading) return;
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
    }

    const seq = (msgSeqRef.current += 1);
    const userMsg: ChatMessage = {
      id: `user-${Date.now()}-${seq}`,
      role: 'user',
      content: trimmed,
      timestamp: new Date().toISOString(),
    };

    const assistantMsgId = `assistant-${Date.now()}-${seq}`;
    const placeholderMsg: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
    };

    // Send recent conversation turns so follow-ups ("intake?", "and mba?", "its email?") stay in context
    const recentHistory = messages
      .filter((m) => m.id !== 'welcome' && !m.isError && m.content.trim().length > 0)
      .slice(-6)
      .map((m) => ({ role: m.role, content: m.content.slice(0, 1500) }));

    // Show KCET Rank Checker only for rank/cutoff queries; auto-close it on unrelated follow-up questions
    setShowRankChecker(KCET_TRIGGER_RE.test(trimmed));

    const controller = new AbortController();
    abortRef.current = controller;

    // Smoothly focus on the new turn and re-enable live auto-follow for this reply
    userScrolledUpRef.current = false;
    const nextUserCount = messages.filter((m) => m.role === 'user').length + 1;
    if (nextUserCount >= AUTO_EXPAND_AFTER_QUESTIONS && !userMinimizedRef.current) {
      setIsExpanded(true);
    }

    setMessages((prev) => [...prev, userMsg, placeholderMsg]);
    setInput('');
    setIsLoading(true);
    setBackendOffline(false);
    if (ADMISSION_TRIGGER_RE.test(trimmed) && !enquiryDismissed && !enquirySubmitted) {
      setEnquiryQuestion(trimmed);
    }

    let fullReply = '';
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
                      relatedQuestions: meta.related_questions ?? [],
                      mode: meta.mode,
                      grounded: meta.grounded,
                      interactionId: meta.interaction_id,
                    }
                  : m,
              ),
            );
          },
          onToken: (token) => {
            fullReply += token;
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsgId ? { ...m, content: m.content + token } : m,
              ),
            );
          },
          onDone: () => {
            abortRef.current = null;
            setIsLoading(false);
            if (voiceReplyEnabled && fullReply.trim()) {
              speakText(fullReply);
            } else if (fullReply.trim()) {
              prefetchKannadaSpeech(fullReply);
            }
          },
        },
        recentHistory,
        controller.signal,
        replyLang,
      );
    } catch (err) {
      abortRef.current = null;
      if (err instanceof DOMException && err.name === 'AbortError') {
        setIsLoading(false);
        return;
      }
      setBackendOffline(true);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsgId
            ? {
                ...m,
                content:
                  "Sorry, I couldn't get a response right now. Please try again in a moment or visit https://aiems.edu.in/.",
                isError: true,
              }
            : m,
        ),
      );
      setIsLoading(false);
    }
  };

  useEffect(() => {
    handleSendRef.current = handleSend;
  });

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void handleSend(input);
  };

  useEffect(() => {
    closeChatRef.current = closeChat;
  });

  useEffect(() => {
    if (!isOpen) return;
    const dialogEl = dialogRef.current;
    if (!dialogEl) return;

    // Prevent wheel scrolling inside AURA (including header/composer or scroll edges) from scrolling the homepage behind it
    const handleWheel = (event: WheelEvent) => {
      if (event.ctrlKey || event.deltaY === 0) return;
      let node = event.target instanceof HTMLElement ? event.target : null;
      while (node && node !== dialogEl) {
        const style = window.getComputedStyle(node);
        const isScrollableY =
          (style.overflowY === 'auto' || style.overflowY === 'scroll') &&
          node.scrollHeight > node.clientHeight + 1;
        if (isScrollableY) {
          const atTop = node.scrollTop <= 0;
          const atBottom = node.scrollTop + node.clientHeight >= node.scrollHeight - 1;
          if ((event.deltaY < 0 && atTop) || (event.deltaY > 0 && atBottom)) {
            event.preventDefault();
          }
          return;
        }
        node = node.parentElement;
      }
      event.preventDefault();
    };

    dialogEl.addEventListener('wheel', handleWheel, { passive: false });
    return () => dialogEl.removeEventListener('wheel', handleWheel);
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen || isClosing || viewMode === 'admin') return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        closeChatRef.current();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [isOpen, isClosing, viewMode]);

  const handleDownloadTranscript = () => {
    const blob = new Blob([buildTranscriptText(messages)], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${BOT_CONFIG.name.toLowerCase()}-chat-${new Date().toISOString().slice(0, 10)}.txt`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const handleRetry = (errorMessageId: string) => {
    if (isLoading) return;
    const idx = messages.findIndex((m) => m.id === errorMessageId);
    if (idx < 0) return;
    const prevUser = [...messages.slice(0, idx)].reverse().find((m) => m.role === 'user');
    if (!prevUser) return;
    const question = prevUser.content;
    setMessages((prev) => prev.filter((m) => m.id !== errorMessageId && m.id !== prevUser.id));
    lastScrolledIdRef.current = null;
    window.setTimeout(() => {
      void handleSendRef.current(question);
    }, 0);
  };

  const handleFeedback = (messageId: string, rating: 'up' | 'down', comment?: string) => {
    const target = messages.find((m) => m.id === messageId);
    if (!target || target.interactionId == null) return;

    setMessages((prev) =>
      prev.map((m) => (m.id === messageId ? { ...m, feedback: rating } : m)),
    );

    void submitFeedback(target.interactionId, rating, comment).catch(() => {
      // Keep UI responsive without surfacing internal errors
    });
  };

  const showSuggestions = messages.length <= 1;
  const lastMessage = messages[messages.length - 1];
  const activeRelatedQuestions =
    !isLoading &&
    lastMessage?.role === 'assistant' &&
    lastMessage.id !== 'welcome' &&
    lastMessage.relatedQuestions &&
    lastMessage.relatedQuestions.length > 0
      ? lastMessage.relatedQuestions
      : [];

  // Gentle check-in after every 2 answered questions (feels natural, never repetitive)
  const answeredCount = messages.filter(
    (m) =>
      m.role === 'assistant' &&
      m.id !== 'welcome' &&
      !m.isError &&
      m.content.trim().length > 0,
  ).length;
  const showFollowUpCheck =
    !chatEnded &&
    !isLoading &&
    lastMessage?.role === 'assistant' &&
    lastMessage.id !== 'welcome' &&
    !lastMessage.isError &&
    answeredCount >= 2 &&
    answeredCount % 2 === 0;
  const followUpInKannada =
    replyLang === 'kn' ||
    (replyLang === 'auto' && /[\u0C80-\u0CFF]/.test(lastMessage?.content ?? ''));

  return (
    <div className="aura-shell fixed right-4 bottom-4 z-50 sm:right-5 sm:bottom-5">
      {/* Expandable Chatbot Panel */}
      {isOpen && (
        <section
          ref={dialogRef}
          role="dialog"
          aria-label="AURA — AIEMS Unified Retrieval Assistant"
          aria-modal="false"
          className={cn(
            isClosing ? 'aura-panel-close' : 'aura-panel-open',
            'mb-3 flex flex-col overflow-hidden overscroll-contain rounded-[8px] border border-[#cfd5df] bg-[#faf9f7] shadow-[0_20px_50px_-12px_rgba(25,47,89,0.24),0_4px_14px_-4px_rgba(25,47,89,0.08)] transition-[width,height,max-width] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]',
            isExpanded
              ? 'h-[min(82vh,700px)] w-[calc(100vw-2rem)] max-w-[540px]'
              : 'h-[min(74vh,590px)] w-[calc(100vw-2rem)] max-w-[404px]',
          )}
        >
          {/* Editorial institutional masthead */}
          <header className="border-b-2 border-[#f36b3b] bg-[#192f59] px-3.5 py-2.5 text-white">
            <div className="grid grid-cols-[auto_1fr_auto] items-center gap-x-2.5 gap-y-0.5">
              <div className="row-span-2 flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-[4px] border border-white/20 bg-white p-0.5">
                <img
                  src={BOT_CONFIG.logoSrc}
                  alt={BOT_CONFIG.logoAlt}
                  className="h-full w-full object-contain"
                />
              </div>

              <div className="flex min-w-0 items-baseline gap-2 self-end">
                <h2
                  className="text-[18px] leading-none font-medium tracking-[0.04em] text-white"
                  style={{ fontFamily: 'var(--font-aura-serif)' }}
                >
                  {BOT_CONFIG.name}
                </h2>
                <span
                  className={cn(
                    'relative -top-[3px] inline-block h-1.5 w-1.5 shrink-0 rounded-full',
                    backendOffline ? 'bg-[#e3a346]' : 'bg-[#5bc482]',
                  )}
                  title={backendOffline ? 'Currently offline' : 'Online'}
                  aria-hidden="true"
                />
                {backendOffline && (
                  <span className="text-[10px] font-medium text-[#f4cb83]">
                    Offline
                  </span>
                )}
              </div>

              <div className="flex shrink-0 items-center gap-0.5 self-center">
                {viewMode === 'chat' && (
                  <button
                    type="button"
                    onClick={() => {
                      const next = !voiceReplyEnabled;
                      setVoiceReplyEnabled(next);
                      if (!next) {
                        stopSpeaking();
                        return;
                      }
                      // Start speaking the latest reply immediately with smooth fade-in at 50% max volume
                      const latestReply = [...messages]
                        .reverse()
                        .find(
                          (m) =>
                            m.role === 'assistant' &&
                            !m.isError &&
                            m.content.trim().length > 0,
                        );
                      if (latestReply && !isLoading) {
                        speakText(latestReply.content);
                      }
                    }}
                    aria-label={voiceReplyEnabled ? 'Mute spoken replies' : 'Speak replies aloud'}
                    aria-pressed={voiceReplyEnabled}
                    title={voiceReplyEnabled ? 'Auto-read replies ON' : 'Auto-read replies OFF'}
                    className={cn(
                      'inline-flex h-7 w-7 items-center justify-center rounded-[4px] transition-colors',
                      voiceReplyEnabled
                        ? 'bg-[#2f855a] text-white'
                        : 'text-white/75 hover:bg-white/12 hover:text-white',
                    )}
                  >
                    {voiceReplyEnabled ? (
                      <Volume2 className="h-[14px] w-[14px]" strokeWidth={1.6} />
                    ) : (
                      <VolumeX className="h-[14px] w-[14px]" strokeWidth={1.6} />
                    )}
                  </button>
                )}
                <button
                  type="button"
                  onClick={() =>
                    setViewMode((prev) => (prev === 'admin' ? 'chat' : 'admin'))
                  }
                  aria-label={viewMode === 'admin' ? 'Return to chat' : 'Admin login'}
                  title={viewMode === 'admin' ? 'Return to chat' : 'Admin login'}
                  className={cn(
                    'inline-flex h-7 w-7 items-center justify-center rounded-[4px] transition-colors',
                    viewMode === 'admin'
                      ? 'bg-[#f36b3b] text-white'
                      : 'text-white/75 hover:bg-white/12 hover:text-white',
                  )}
                >
                  <Lock className="h-[13.5px] w-[13.5px]" strokeWidth={1.6} />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setIsExpanded((prev) => {
                      const next = !prev;
                      userMinimizedRef.current = !next;
                      return next;
                    });
                  }}
                  aria-label={isExpanded ? 'Compact chat window' : 'Expand chat window'}
                  className="hidden h-7 w-7 items-center justify-center rounded-[4px] text-white/75 transition-colors hover:bg-white/12 hover:text-white sm:inline-flex"
                >
                  {isExpanded ? (
                    <Minimize2 className="h-[13.5px] w-[13.5px]" strokeWidth={1.6} />
                  ) : (
                    <Maximize2 className="h-[13.5px] w-[13.5px]" strokeWidth={1.6} />
                  )}
                </button>
                {viewMode === 'chat' && (
                  <button
                    type="button"
                    onClick={handleClear}
                    aria-label="Clear conversation"
                    title="Clear conversation"
                    className="inline-flex h-7 w-7 items-center justify-center rounded-[4px] text-white/75 transition-colors hover:bg-white/12 hover:text-white"
                  >
                    <Trash2 className="h-[13.5px] w-[13.5px]" strokeWidth={1.6} />
                  </button>
                )}
                <button
                  type="button"
                  onClick={closeChat}
                  aria-label="Close AURA assistant"
                  className="inline-flex h-7 w-7 items-center justify-center rounded-[4px] text-white/75 transition-colors hover:bg-white/12 hover:text-white"
                >
                  <X className="h-[15px] w-[15px]" strokeWidth={1.7} />
                </button>
              </div>

              <p className="col-span-2 self-start text-[10.5px] leading-tight font-normal tracking-[0.015em] text-[#c8d4e8]">
                {BOT_CONFIG.fullName}
              </p>
            </div>
          </header>

          {viewMode === 'admin' ? (
            <AdminPanel
              onBackToChat={() => setViewMode('chat')}
              onKnowledgeUpdated={() => {
                void fetchHealth()
                  .then(() => {
                    setBackendOffline(false);
                  })
                  .catch(() => {});
              }}
            />
          ) : (
            <>
              {/* Messages transcript area */}
              <div
                ref={messagesContainerRef}
                onScroll={handleTranscriptScroll}
                onWheel={(e) => {
                  if (isLoading && e.deltaY < 0) {
                    userScrolledUpRef.current = true;
                  }
                }}
                onTouchMove={() => {
                  if (isLoading) {
                    userScrolledUpRef.current = true;
                  }
                }}
                className="aura-scroll overscroll-contain relative flex-1 space-y-3.5 overflow-y-auto px-4 py-4"
                aria-live="polite"
                aria-atomic="false"
              >
                {messages.map((message) => {
                  const isFocusAnchor = message.id === latestFocusId && message.id !== 'welcome';
                  const isLatestAssistant =
                    message.id === latestAssistantId && message.id !== 'welcome';
                  if (message.role === 'assistant' && !message.content && isLoading) {
                    return (
                      <div key={message.id} ref={latestAssistantRef} className="aura-answer-in flex items-start gap-2.5">
                        <div
                          className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] bg-[#192f59] text-[12px] font-medium text-white"
                          style={{ fontFamily: 'var(--font-aura-serif)' }}
                          aria-hidden="true"
                        >
                          A
                        </div>
                        <div
                          className="flex items-center gap-2.5 rounded-[6px] rounded-tl-[2px] border border-[#e2e5ec] border-l-2 border-l-[#192f59]/30 bg-white px-3.5 py-2.5"
                          aria-label="Assistant is typing"
                        >
                          <div className="flex items-center gap-1" aria-hidden="true">
                            <span className="aura-pulse-sq h-1.5 w-1.5 rounded-[1px] bg-[#192f59]" />
                            <span className="aura-pulse-sq h-1.5 w-1.5 rounded-[1px] bg-[#192f59]" />
                            <span className="aura-pulse-sq h-1.5 w-1.5 rounded-[1px] bg-[#192f59]" />
                          </div>
                          <span className="text-[11.5px] font-normal text-[#647084]">
                            Searching college records…
                          </span>
                        </div>
                      </div>
                    );
                  }
                  if (isFocusAnchor) {
                    return (
                      <div key={message.id} ref={latestTurnRef}>
                        <ChatMessageItem
                          message={message}
                          onFeedback={handleFeedback}
                          onSpeak={speakText}
                          onRetry={handleRetry}
                        />
                      </div>
                    );
                  }
                  if (isLatestAssistant) {
                    return (
                      <div key={message.id} ref={latestAssistantRef}>
                        <ChatMessageItem
                          message={message}
                          onFeedback={handleFeedback}
                          onSpeak={speakText}
                          onRetry={handleRetry}
                          isStreaming={isLoading}
                        />
                      </div>
                    );
                  }
                  return (
                    <ChatMessageItem
                      key={message.id}
                      message={message}
                      onFeedback={handleFeedback}
                      onSpeak={speakText}
                      onRetry={handleRetry}
                    />
                  );
                })}

                {showSuggestions && (
                  <div className="space-y-2.5 pl-[34px] pt-0.5">
                    <SuggestedQuestions
                      onSelect={(q) => void handleSend(q)}
                      disabled={isLoading}
                    />
                    <button
                      type="button"
                      onClick={() => setShowRankChecker((prev) => !prev)}
                      className="flex w-full items-center justify-between gap-2 rounded-[6px] border border-[#e4c6b7] bg-[#fcf7f4] px-3 py-2 text-left text-[11.5px] font-medium text-[#8a3a19] transition-colors hover:border-[#d95b2b] hover:bg-[#f8eee8]"
                    >
                      <span className="inline-flex items-center gap-2">
                        <Calculator className="h-3.5 w-3.5" strokeWidth={1.6} aria-hidden="true" />
                        <span>
                          {showRankChecker ? 'Hide KCET Rank Checker' : 'Try KCET Rank Checker'}
                        </span>
                      </span>
                      <ArrowUpRight className="h-3.5 w-3.5 opacity-70" strokeWidth={1.6} aria-hidden="true" />
                    </button>
                  </div>
                )}

                {showRankChecker && (
                  <div className="pl-[34px] pt-0.5">
                    <RankCheckerCard onClose={() => setShowRankChecker(false)} />
                  </div>
                )}

                {!chatEnded && !isLoading && enquiryQuestion && !enquiryDismissed && (
                  <div className="pl-[34px] pt-1">
                    <AdmissionEnquiryCard
                      question={enquiryQuestion}
                      sessionId={sessionId}
                      onDismiss={() => setEnquiryDismissed(true)}
                      onSubmitted={() => setEnquirySubmitted(true)}
                    />
                  </div>
                )}

                {showFollowUpCheck && (
                  <div
                    role="region"
                    aria-label="Follow-up check"
                    className="aura-answer-in flex items-start gap-2.5"
                  >
                    <div
                      className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] bg-[#192f59] text-[12px] font-medium text-white"
                      style={{ fontFamily: 'var(--font-aura-serif)' }}
                      aria-hidden="true"
                    >
                      A
                    </div>
                    <div className="max-w-[90%] rounded-[6px] rounded-tl-[2px] border border-[#e2e5ec] border-l-2 border-l-[#192f59]/30 bg-white px-3.5 py-2.5">
                      <p
                        lang={followUpInKannada ? 'kn' : undefined}
                        className={cn(
                          'text-[#283141]',
                          followUpInKannada
                            ? 'aura-kn-chip text-[13.5px] leading-[1.65]'
                            : 'text-[13px] leading-[1.5]',
                        )}
                      >
                        {followUpInKannada
                          ? 'ಬೇರೆ ಏನಾದರೂ ಸಹಾಯ ಬೇಕಾ?'
                          : 'Anything else I can help you with?'}
                      </p>
                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => inputRef.current?.focus({ preventScroll: true })}
                          className="rounded-[4px] bg-[#192f59] px-2.5 py-1 text-[10.5px] font-medium text-white transition-colors hover:bg-[#142442]"
                        >
                          {followUpInKannada ? 'ಹೌದು, ಕೇಳಿ' : 'Ask another'}
                        </button>
                        <button
                          type="button"
                          onClick={handleEndChat}
                          className="rounded-[4px] border border-[#cfd5df] bg-white px-2.5 py-1 text-[10.5px] font-medium text-[#4c5769] transition-colors hover:border-[#d95b2b] hover:text-[#8a3a19]"
                        >
                          {followUpInKannada ? 'ಇಲ್ಲ, ಸಾಕು' : 'No, end chat'}
                        </button>
                      </div>
                    </div>
                  </div>
                )}

                {!chatEnded && activeRelatedQuestions.length > 0 && (
                  <div className="space-y-1.5 pl-[34px] pt-1" aria-label="Related questions">
                    <p className="text-[10px] font-medium uppercase tracking-[0.11em] text-[#647084]">
                      Related questions
                    </p>
                    <div className="divide-y divide-[#e6e8ee] overflow-hidden rounded-[6px] border border-[#dce0e7] bg-white">
                      {activeRelatedQuestions.map((question) => (
                        <button
                          key={question}
                          type="button"
                          disabled={isLoading}
                          onClick={() => void handleSend(question)}
                          className="group flex w-full items-center justify-between gap-2 px-3 py-1.5 text-left text-[11.5px] leading-[1.4] font-normal text-[#1d2b44] transition-colors hover:bg-[#f6f5f2] hover:text-[#192f59] disabled:opacity-50"
                        >
                          <span
                            className={cn(
                              'min-w-0 flex-1',
                              /[\u0C80-\u0CFF]/.test(question) &&
                                'aura-kn-chip text-[12px] leading-[1.65]',
                            )}
                          >
                            {question}
                          </span>
                          <ArrowUpRight
                            className="h-3 w-3 shrink-0 text-[#9aa3b2] transition-colors group-hover:text-[#d95b2b]"
                            strokeWidth={1.6}
                            aria-hidden="true"
                          />
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {chatEnded && (
                  <div
                    role="status"
                    className="aura-answer-in pl-[34px] pt-1"
                  >
                    <div className="rounded-[6px] border border-[#d7dce4] border-l-[3px] border-l-[#2f855a] bg-white p-4">
                      <h3
                        className="text-[15px] font-semibold tracking-[-0.01em] text-[#192f59]"
                        style={{ fontFamily: 'var(--font-aura-serif)' }}
                      >
                        Thank you for chatting with AURA
                      </h3>
                      <p className="mt-1.5 text-[12.5px] leading-[1.58] text-[#4c5769]">
                        We hope this helped! Please confirm official dates, fees, and notices on{' '}
                        <a
                          href="https://aiems.edu.in/"
                          target="_blank"
                          rel="noopener noreferrer"
                          className="font-medium text-[#192f59] underline decoration-[#192f59]/30 underline-offset-2 hover:text-[#c94e22] hover:decoration-[#c94e22]"
                        >
                          aiems.edu.in
                        </a>
                        . Have a great day ahead.
                      </p>
                      <div className="mt-3 flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={handleDownloadTranscript}
                          className="inline-flex items-center gap-1.5 rounded-[4px] border border-[#cfd5df] bg-white px-2.5 py-1.5 text-[11.5px] font-medium text-[#192f59] transition-colors hover:border-[#192f59] hover:bg-[#f4f6fa]"
                        >
                          <Download className="h-3.5 w-3.5" strokeWidth={1.7} aria-hidden="true" />
                          <span>Save Chat</span>
                        </button>
                        <button
                          type="button"
                          onClick={handleClear}
                          className="rounded-[4px] bg-[#192f59] px-3 py-1.5 text-[11.5px] font-medium text-white transition-colors hover:bg-[#142442]"
                        >
                          Start New Chat
                        </button>
                        <button
                          type="button"
                          onClick={closeChat}
                          className="rounded-[4px] border border-[#cfd5df] bg-white px-3 py-1.5 text-[11.5px] font-medium text-[#4c5769] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
                        >
                          Close
                        </button>
                      </div>
                      <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-[#eceef2] pt-2.5 text-[10.5px] text-[#5b6472]">
                        <span>Need help from staff?</span>
                        <a
                          href={BOT_CONFIG.admissionsPhoneHref}
                          className="inline-flex items-center gap-1 font-medium text-[#192f59] hover:text-[#c94e22]"
                        >
                          <Phone className="h-3 w-3" strokeWidth={1.7} aria-hidden="true" />
                          <span>Call Admissions</span>
                        </a>
                        <a
                          href={BOT_CONFIG.admissionsEmailHref}
                          className="inline-flex items-center gap-1 font-medium text-[#192f59] hover:text-[#c94e22]"
                        >
                          <Mail className="h-3 w-3" strokeWidth={1.7} aria-hidden="true" />
                          <span>Email</span>
                        </a>
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* Unified handcrafted input composer (or calm restart bar after End Chat) */}
              {chatEnded ? (
                <div className="border-t border-[#dde1e8] bg-white px-3.5 py-3 text-center">
                  <p className="text-[11.5px] text-[#5b6472]">
                    This conversation has ended.{' '}
                    <button
                      type="button"
                      onClick={handleClear}
                      className="font-semibold text-[#192f59] underline decoration-[#192f59]/30 underline-offset-2 hover:text-[#c94e22] hover:decoration-[#c94e22]"
                    >
                      Start a new chat
                    </button>
                  </p>
                </div>
              ) : (
              <form
                onSubmit={handleSubmit}
                className="border-t border-[#dde1e8] bg-white px-3.5 py-2.5"
              >
                {voiceNotice && (
                  <p className="mb-2 break-words rounded-[4px] border border-[#e8d1a2] bg-[#fcf6ea] px-2.5 py-1.5 text-[10.5px] leading-snug text-[#7c4d0f]">
                    {voiceNotice}
                  </p>
                )}
                <div
                  className={cn(
                    'flex items-center gap-1 rounded-[6px] border bg-white pl-3 pr-1 transition-colors focus-within:border-[#192f59] focus-within:ring-2 focus-within:ring-[#192f59]/10',
                    isListening ? 'border-[#c43636] bg-[#fdf5f4]' : 'border-[#cfd5df]',
                  )}
                >
                  <input
                    ref={inputRef}
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={
                      isTranscribing
                        ? 'Transcribing audio…'
                        : isListening
                          ? 'Listening…'
                          : 'Ask a question about AIEMS…'
                    }
                    aria-label="Ask AURA a question about AIEMS"
                    disabled={isLoading || isTranscribing}
                    maxLength={500}
                    className="h-10 min-w-0 flex-1 bg-transparent text-[13px] font-normal text-[#1c2533] placeholder:text-[#8c95a6] focus:outline-none disabled:opacity-60"
                  />
                  <button
                    type="button"
                    onClick={handleToggleVoice}
                    disabled={isLoading || isTranscribing}
                    aria-label={isListening ? 'Stop voice input' : 'Start voice input'}
                    aria-pressed={isListening}
                    title={isListening ? 'Stop listening' : 'Speak your question'}
                    className={cn(
                      'inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-[4px] transition-colors disabled:opacity-45',
                      isListening
                        ? 'bg-[#c43636] text-white'
                        : 'text-[#5b6472] hover:bg-[#f2f3f6] hover:text-[#192f59]',
                    )}
                  >
                    {isListening ? (
                      <MicOff className="h-[15px] w-[15px]" strokeWidth={1.7} />
                    ) : (
                      <Mic className="h-[15px] w-[15px]" strokeWidth={1.6} />
                    )}
                  </button>
                  {isLoading ? (
                    <button
                      type="button"
                      onClick={handleStopStreaming}
                      aria-label="Stop response"
                      title="Stop generating"
                      className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-[4px] border border-[#e2b4b2] bg-[#fdf5f4] text-[#9b2c2c] transition-colors hover:bg-[#f9e5e3]"
                    >
                      <Square className="h-3 w-3 fill-current" />
                    </button>
                  ) : (
                    <Button
                      type="submit"
                      size="icon"
                      disabled={!input.trim()}
                      aria-label="Send message"
                      className="h-8 w-8 shrink-0 rounded-[4px] bg-[#192f59] text-white hover:bg-[#142442] disabled:bg-[#d8dde6] disabled:text-[#8a94a6] disabled:opacity-100"
                    >
                      <Send className="h-[14px] w-[14px]" strokeWidth={1.7} />
                    </Button>
                  )}
                </div>

                <div className="mt-2 flex items-center justify-between gap-2 text-[10px]">
                  <div className="flex items-center gap-1.5" role="group" aria-label="Reply language">
                    <span className="text-[#7b8597]">Reply:</span>
                    <div className="inline-flex overflow-hidden rounded-[4px] border border-[#dde1e8] bg-[#f7f7f5]">
                      {(
                        [
                          { value: 'auto', label: 'Auto' },
                          { value: 'en', label: 'English' },
                          { value: 'kn', label: 'ಕನ್ನಡ' },
                        ] as const
                      ).map((opt) => (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => setReplyLang(opt.value)}
                          aria-pressed={replyLang === opt.value}
                          className={cn(
                            'px-2 py-0.5 font-medium transition-colors',
                            opt.value === 'kn' && 'aura-kn-chip',
                            replyLang === opt.value
                              ? 'bg-[#192f59] text-white'
                              : 'text-[#4c5769] hover:text-[#192f59]',
                          )}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  {messages.length > 1 ? (
                    <button
                      type="button"
                      onClick={handleEndChat}
                      className="shrink-0 rounded-[4px] border border-[#e4c6b7] bg-[#fcf7f4] px-2 py-0.5 text-[10px] font-medium text-[#8a3a19] transition-colors hover:border-[#d95b2b] hover:bg-[#f8eee8]"
                    >
                      End chat
                    </button>
                  ) : (
                    <span className="truncate text-[#7b8597]">Confirm on aiems.edu.in</span>
                  )}
                </div>
                <p className="mt-1 text-[9.5px] leading-tight text-[#8c95a6]">
                  {BOT_CONFIG.privacyNotice}
                </p>
              </form>
              )}
            </>
          )}
        </section>
      )}

      {/* Tailored institutional launcher + brief intro/hover prompt */}
      <div className="relative flex flex-col items-end gap-2">
        {!isOpen && (showAutoTeaser || isHoveringLauncher) && (
          <div
            role="status"
            aria-live="polite"
            className="aiems-chat-enter relative max-w-[262px] rounded-[6px] border border-[#cfd5df] border-l-[3px] border-l-[#f36b3b] bg-white px-3.5 py-2.5 text-left shadow-[0_14px_34px_-10px_rgba(25,47,89,0.22),0_2px_8px_-2px_rgba(25,47,89,0.08)]"
          >
            <div className="flex items-start justify-between gap-2">
              <button
                type="button"
                onClick={openChat}
                className="text-left text-[12px] leading-[1.48] font-normal text-[#283141] transition-colors hover:text-[#192f59]"
              >
                Skip the searching —{' '}
                <strong className="font-semibold text-[#192f59]">AURA</strong> finds any
                AIEMS info in seconds.
              </button>
              <button
                type="button"
                aria-label="Dismiss prompt"
                onClick={() => {
                  setShowAutoTeaser(false);
                  setIsHoveringLauncher(false);
                  teaserDismissedRef.current = true;
                }}
                className="-mt-0.5 -mr-1 shrink-0 rounded-[3px] p-0.5 text-[#8a94a6] transition-colors hover:bg-[#f2f3f6] hover:text-[#192f59]"
              >
                <X className="h-3 w-3" strokeWidth={1.7} />
              </button>
            </div>
            <span
              className="pointer-events-none absolute -bottom-[5px] right-6 h-2.5 w-2.5 rotate-45 border-r border-b border-[#cfd5df] bg-white"
              aria-hidden="true"
            />
          </div>
        )}

        <button
          type="button"
          onClick={() => {
            if (isOpen && !isClosing) {
              closeChat();
            } else {
              openChat();
            }
          }}
          onMouseEnter={() => {
            if (!isOpen) setIsHoveringLauncher(true);
          }}
          onMouseLeave={() => setIsHoveringLauncher(false)}
          onFocus={() => {
            if (!isOpen) setIsHoveringLauncher(true);
          }}
          onBlur={() => setIsHoveringLauncher(false)}
          aria-expanded={isOpen && !isClosing}
          aria-label={isOpen && !isClosing ? 'Close AURA' : 'Ask AURA'}
          className="inline-flex h-13 items-center gap-2.5 rounded-[8px] border border-[#d65526] bg-[#f36b3b] px-5 text-white shadow-[0_12px_30px_-8px_rgba(243,107,59,0.55)] transition-[background-color,transform,box-shadow] duration-200 hover:bg-[#de5829] hover:shadow-[0_14px_32px_-6px_rgba(243,107,59,0.65)] active:scale-[0.97]"
        >
          {isOpen && !isClosing ? (
            <X className="h-[18px] w-[18px] text-white transition-transform duration-200" strokeWidth={1.9} aria-hidden="true" />
          ) : (
            <MessageSquare className="h-[18px] w-[18px] text-white transition-transform duration-200" strokeWidth={1.9} aria-hidden="true" />
          )}
          <span className="hidden text-[14.5px] font-semibold tracking-[0.02em] sm:inline">
            {isOpen && !isClosing ? 'Close AURA' : 'Ask AURA'}
          </span>
        </button>
      </div>
    </div>
  );
}

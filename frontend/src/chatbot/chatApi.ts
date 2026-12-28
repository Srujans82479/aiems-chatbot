import type { ChatApiResponse, ChatSource, HealthResponse } from '@/chatbot/types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return response.json() as Promise<HealthResponse>;
}

export interface CutoffDataset {
  label: string;
  rows: Array<{ branch: string; closingRank: number | null; note?: string }>;
}

export interface CutoffsResponse {
  college_code: string;
  source_url: string;
  years: Record<'2025' | '2026', CutoffDataset>;
}

export async function fetchCutoffs(): Promise<CutoffsResponse> {
  const response = await fetch(`${API_BASE}/api/cutoffs`);
  if (!response.ok) {
    throw new Error(`Failed to fetch cutoffs (${response.status})`);
  }
  return response.json() as Promise<CutoffsResponse>;
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
}

export type ReplyLanguage = 'auto' | 'en' | 'kn' | 'both';

export async function sendChatMessage(
  question: string,
  sessionId: string,
  history: ChatHistoryMessage[] = [],
  language: ReplyLanguage = 'auto',
): Promise<ChatApiResponse> {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, session_id: sessionId, history, language }),
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody.detail) detail = errBody.detail;
    } catch {
      // Keep fallback message
    }
    throw new Error(detail);
  }

  return response.json() as Promise<ChatApiResponse>;
}

export interface StreamCallbacks {
  onMeta: (meta: {
    sources: ChatSource[];
    related_questions?: string[];
    mode: 'retrieval_only' | 'llm' | 'fallback';
    grounded: boolean;
    session_id: string;
    interaction_id: number;
  }) => void;
  onToken: (token: string) => void;
  onDone: () => void;
}

/**
 * Streams a grounded RAG answer from FastAPI using Server-Sent Events (SSE).
 * Falls back cleanly to standard JSON POST if streaming is unavailable.
 */
export async function streamChatMessage(
  question: string,
  sessionId: string,
  callbacks: StreamCallbacks,
  history: ChatHistoryMessage[] = [],
  signal?: AbortSignal,
  language: ReplyLanguage = 'auto',
): Promise<void> {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ question, session_id: sessionId, history, language }),
    signal,
  });

  if (!response.ok || !response.body) {
    const data = await sendChatMessage(question, sessionId, history, language);
    callbacks.onMeta({
      sources: data.sources,
      related_questions: data.related_questions ?? [],
      mode: data.mode,
      grounded: data.grounded,
      session_id: data.session_id,
      interaction_id: data.interaction_id,
    });
    callbacks.onToken(data.answer);
    callbacks.onDone();
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const events = buffer.split('\n\n');
    buffer = events.pop() ?? '';

    for (const rawEvent of events) {
      const dataLine = rawEvent
        .split('\n')
        .find((line) => line.startsWith('data: '));
      if (!dataLine) continue;

      const jsonText = dataLine.slice(6).trim();
      if (!jsonText) continue;

      const payload = JSON.parse(jsonText) as
        | {
            type: 'meta';
            sources: ChatSource[];
            related_questions?: string[];
            mode: 'retrieval_only' | 'llm' | 'fallback';
            grounded: boolean;
            session_id: string;
            interaction_id: number;
          }
        | { type: 'token'; content: string }
        | { type: 'done' }
        | { type: 'error'; detail: string };

      if (payload.type === 'meta') {
        callbacks.onMeta({
          sources: payload.sources,
          related_questions: payload.related_questions ?? [],
          mode: payload.mode,
          grounded: payload.grounded,
          session_id: payload.session_id,
          interaction_id: payload.interaction_id,
        });
      } else if (payload.type === 'token') {
        callbacks.onToken(payload.content);
      } else if (payload.type === 'error') {
        throw new Error(payload.detail);
      } else if (payload.type === 'done') {
        callbacks.onDone();
        return;
      }
    }
  }

  callbacks.onDone();
}

export async function submitFeedback(
  interactionId: number,
  rating: 'up' | 'down',
  comment?: string,
): Promise<void> {
  const response = await fetch(`${API_BASE}/api/feedback`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      interaction_id: interactionId,
      rating,
      comment: comment ?? null,
    }),
  });
  if (!response.ok) {
    throw new Error('Could not save feedback');
  }
}

/* ── Admin Login & Knowledge-Base Management APIs ────────────────────────── */

export interface AdminLoginResult {
  token: string;
  username: string;
  expires_at: number;
}

export interface AdminDocument {
  id: number;
  filename: string;
  title: string;
  category: string;
  source_url: string | null;
  chunk_count: number;
  updated_at: string;
}

export interface AdminDocumentDetail {
  filename: string;
  title: string;
  category: string;
  source_url: string | null;
  content: string;
  editable: boolean;
}

export interface ReindexResult {
  status: string;
  documents_indexed: number;
  chunks_indexed: number;
}

export interface OfficialSiteSyncResult {
  status: string;
  changed: boolean;
  pages_checked: number;
  pages_fetched: number;
  synced_at: string;
  documents_indexed: number;
  chunks_indexed: number;
  errors: string[];
}

async function parseError(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    return body.detail || fallback;
  } catch {
    return fallback;
  }
}

function authHeaders(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export async function adminLogin(username: string, password: string): Promise<AdminLoginResult> {
  const response = await fetch(`${API_BASE}/api/admin/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Invalid username or password.'));
  }
  return response.json() as Promise<AdminLoginResult>;
}

export async function listAdminDocuments(token: string): Promise<AdminDocument[]> {
  const response = await fetch(`${API_BASE}/api/admin/documents`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Session expired. Please log in again.'));
  }
  return response.json() as Promise<AdminDocument[]>;
}

export async function readAdminDocument(
  token: string,
  filename: string,
): Promise<AdminDocumentDetail> {
  const response = await fetch(
    `${API_BASE}/api/admin/documents/${encodeURIComponent(filename)}`,
    { headers: authHeaders(token) },
  );
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not load document.'));
  }
  return response.json() as Promise<AdminDocumentDetail>;
}

export async function saveAdminNote(
  token: string,
  payload: {
    filename?: string;
    title: string;
    category: string;
    source_url?: string;
    content: string;
  },
  isEdit: boolean,
): Promise<ReindexResult> {
  const url =
    isEdit && payload.filename
      ? `${API_BASE}/api/admin/documents/${encodeURIComponent(payload.filename)}`
      : `${API_BASE}/api/admin/notes`;
  const response = await fetch(url, {
    method: isEdit ? 'PUT' : 'POST',
    headers: {
      ...authHeaders(token),
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Failed to save information.'));
  }
  return response.json() as Promise<ReindexResult>;
}

export async function uploadAdminFile(token: string, file: File): Promise<ReindexResult> {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch(`${API_BASE}/api/admin/documents`, {
    method: 'POST',
    headers: authHeaders(token),
    body: form,
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Upload failed.'));
  }
  return response.json() as Promise<ReindexResult>;
}

export async function deleteAdminDocument(
  token: string,
  filename: string,
): Promise<ReindexResult> {
  const response = await fetch(
    `${API_BASE}/api/admin/documents/${encodeURIComponent(filename)}`,
    {
      method: 'DELETE',
      headers: authHeaders(token),
    },
  );
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not delete document.'));
  }
  return response.json() as Promise<ReindexResult>;
}

export async function reindexAdminKnowledgeBase(token: string): Promise<ReindexResult> {
  const response = await fetch(`${API_BASE}/api/admin/reindex`, {
    method: 'POST',
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Re-index failed.'));
  }
  return response.json() as Promise<ReindexResult>;
}

export async function syncOfficialWebsite(token: string): Promise<OfficialSiteSyncResult> {
  const response = await fetch(`${API_BASE}/api/admin/sync-website`, {
    method: 'POST',
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Website sync failed.'));
  }
  return response.json() as Promise<OfficialSiteSyncResult>;
}

export interface AnalyticsCountItem {
  question: string;
  count: number;
}

export interface FeedbackNoteItem {
  question: string;
  comment: string | null;
  created_at: string;
}

export interface AdminAnalytics {
  total_chats: number;
  grounded_count: number;
  fallback_count: number;
  feedback_up: number;
  feedback_down: number;
  custom_qa_count: number;
  top_questions: AnalyticsCountItem[];
  unanswered_questions: AnalyticsCountItem[];
  recent_feedback?: FeedbackNoteItem[];
}

export interface CustomQAItem {
  id: number;
  question_triggers: string;
  answer: string;
  category: string;
  source_url: string | null;
  updated_at: string;
}

export async function fetchAdminAnalytics(token: string): Promise<AdminAnalytics> {
  const response = await fetch(`${API_BASE}/api/admin/analytics`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not load analytics.'));
  }
  return response.json() as Promise<AdminAnalytics>;
}

export async function listCustomQA(token: string): Promise<CustomQAItem[]> {
  const response = await fetch(`${API_BASE}/api/admin/qa`, {
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not load custom Q&A entries.'));
  }
  return response.json() as Promise<CustomQAItem[]>;
}

export async function polishCustomQA(
  token: string,
  payload: { question_triggers: string; answer: string },
): Promise<{ polished_answer: string; used_ai: boolean }> {
  const response = await fetch(`${API_BASE}/api/admin/qa/polish`, {
    method: 'POST',
    headers: { ...authHeaders(token), 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not polish answer.'));
  }
  return response.json() as Promise<{ polished_answer: string; used_ai: boolean }>;
}

export async function saveCustomQA(
  token: string,
  payload: {
    question_triggers: string;
    answer: string;
    category: string;
    source_url?: string;
    auto_format?: boolean;
  },
  editId?: number,
): Promise<CustomQAItem> {
  const url = editId
    ? `${API_BASE}/api/admin/qa/${editId}`
    : `${API_BASE}/api/admin/qa`;
  const response = await fetch(url, {
    method: editId ? 'PUT' : 'POST',
    headers: { ...authHeaders(token), 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not save Q&A entry.'));
  }
  return response.json() as Promise<CustomQAItem>;
}

export async function deleteCustomQA(token: string, id: number): Promise<void> {
  const response = await fetch(`${API_BASE}/api/admin/qa/${id}`, {
    method: 'DELETE',
    headers: authHeaders(token),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not delete Q&A entry.'));
  }
}

export async function transcribeAudioBlob(
  audioBlob: Blob,
  language: 'auto' | 'en-IN' | 'kn-IN' | 'hi-IN' = 'auto',
): Promise<{ text: string; language: string }> {
  const ext = audioBlob.type.includes('ogg')
    ? 'ogg'
    : audioBlob.type.includes('mp4')
      ? 'mp4'
      : 'webm';
  const form = new FormData();
  form.append('audio', audioBlob, `voice.${ext}`);
  form.append('language', language);

  const response = await fetch(`${API_BASE}/api/transcribe`, {
    method: 'POST',
    body: form,
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not transcribe voice recording.'));
  }
  const data = (await response.json()) as { text?: string; language?: string };
  return { text: (data.text ?? '').trim(), language: data.language ?? 'en' };
}

/**
 * Calls optional ElevenLabs backend TTS proxy; returns null when unconfigured
 * or unavailable so ChatWidget falls back seamlessly to free browser speech.
 */
export async function synthesizeSpeechBlob(text: string): Promise<Blob | null> {
  try {
    const response = await fetch(`${API_BASE}/api/tts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    if (!response.ok) return null;
    return await response.blob();
  } catch {
    return null;
  }
}

export interface AdmissionEnquiryItem {
  id: number;
  name: string;
  phone: string;
  question: string | null;
  created_at: string;
}

export async function submitAdmissionEnquiry(payload: {
  name: string;
  phone: string;
  question?: string;
  session_id?: string;
}): Promise<AdmissionEnquiryItem> {
  const response = await fetch(`${API_BASE}/api/enquiries`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not save your contact details.'));
  }
  return (await response.json()) as AdmissionEnquiryItem;
}

export async function listAdminEnquiries(token: string): Promise<AdmissionEnquiryItem[]> {
  const response = await fetch(`${API_BASE}/api/admin/enquiries`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not load enquiries.'));
  }
  return (await response.json()) as AdmissionEnquiryItem[];
}

export async function deleteAdminEnquiry(token: string, id: number): Promise<void> {
  const response = await fetch(`${API_BASE}/api/admin/enquiries/${id}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) {
    throw new Error(await parseError(response, 'Could not delete enquiry.'));
  }
}

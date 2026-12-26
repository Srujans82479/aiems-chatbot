import type { ChatApiResponse, ChatSource, HealthResponse } from '@/types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/health`);
  if (!response.ok) {
    throw new Error(`Health check failed (${response.status})`);
  }
  return response.json() as Promise<HealthResponse>;
}

export interface ChatHistoryMessage {
  role: 'user' | 'assistant';
  content: string;
}

export async function sendChatMessage(
  question: string,
  sessionId: string,
  history: ChatHistoryMessage[] = [],
): Promise<ChatApiResponse> {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, session_id: sessionId, history }),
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
): Promise<void> {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ question, session_id: sessionId, history }),
    signal,
  });

  if (!response.ok || !response.body) {
    const data = await sendChatMessage(question, sessionId, history);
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

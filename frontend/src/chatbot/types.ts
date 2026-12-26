export interface ChatSource {
  title: string;
  source_file: string;
  source_url?: string | null;
  category?: string | null;
  excerpt: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: ChatSource[];
  relatedQuestions?: string[];
  mode?: 'retrieval_only' | 'llm' | 'fallback';
  grounded?: boolean;
  timestamp: string;
  feedback?: 'up' | 'down' | null;
  interactionId?: number | null;
  isError?: boolean;
}

export interface ChatApiResponse {
  answer: string;
  sources: ChatSource[];
  related_questions?: string[];
  mode: 'retrieval_only' | 'llm' | 'fallback';
  grounded: boolean;
  session_id: string;
  interaction_id: number;
}

export interface HealthResponse {
  status: string;
  llm_provider: string;
  embedding_model: string;
  indexed_chunks: number;
  documents_count: number;
}

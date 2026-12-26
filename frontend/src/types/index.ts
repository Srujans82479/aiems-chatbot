export interface NavLinkItem {
  label: string;
  href: string;
  external?: boolean;
  icon?: string;
  children?: NavLinkItem[];
}

export interface MegaMenuGroup {
  heading: string;
  items: NavLinkItem[];
}

export interface HeroSlide {
  id: string;
  image: string;
  alt: string;
  eyebrow?: string;
  title?: string;
  ctaLabel?: string;
  ctaHref?: string;
  objectPosition?: string;
  isBannerGraphic?: boolean;
}

export interface DiscoverCard {
  title: string;
  href: string;
  image: string;
  alt: string;
}

export interface NewsItem {
  title: string;
  subtitle: string;
  href: string;
}

export interface BestPractice {
  number: number;
  title: string;
  inception: string;
  status: string;
  objectives: string[];
}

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

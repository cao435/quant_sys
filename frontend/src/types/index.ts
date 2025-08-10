// Paper types
export interface Paper {
  id: number;
  arxiv_id: string;
  arxiv_url?: string;
  pdf_url?: string;
  title: string;
  abstract?: string;
  authors?: string[];
  categories?: string[];
  primary_category?: string;
  published_date?: string;
  updated_date?: string;
  submitted_date?: string;
  pdf_path?: string;
  pdf_size?: number;
  is_downloaded: boolean;
  is_processed: boolean;
  is_embedded: boolean;
  processing_error?: string;
  text_content?: string;
  chunk_count?: number;
  word_count?: number;
  citation_count?: number;
  download_count?: number;
  view_count?: number;
  embedding_model?: string;
  embedding_created_at?: string;
  relevance_score?: number;
  quality_score?: number;
  paper_metadata?: any;
  tags?: string[];
  created_at: string;
  updated_at: string;
}

// Search result types
export interface SearchResult {
  id: string;
  text: string;
  metadata: {
    paper_id: number;
    arxiv_id: string;
    chunk_index: number;
    chunk_type: string;
    word_count: number;
    paper_title: string;
    paper_authors: string[];
    paper_categories: string[];
    created_at: string;
  };
  similarity_score: number;
  distance: number;
}

export interface SearchResponse {
  success: boolean;
  results: SearchResult[];
  query: string;
  total_results: number;
  search_time: number;
  error?: string;
}

// API response types
export interface PaginatedResponse<T> {
  success: boolean;
  data: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
  error?: string;
}

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  message?: string;
  error?: string;
}

// Pipeline types
export interface ProcessingStatus {
  success: boolean;
  paper_id: number;
  arxiv_id: string;
  steps_completed: string[];
  errors: string[];
  processing_time: number;
  pdf_processing?: {
    file_size: number;
    char_count: number;
    word_count: number;
    page_count: number;
  };
  text_chunking?: {
    total_chunks: number;
    chunk_types: Record<string, number>;
  };
  embedding_generation?: {
    total_chunks: number;
    successful_embeddings: number;
    failed_embeddings: number;
    embedding_model: string;
  };
  chromadb_storage?: {
    chunks_added: number;
    collection_size: number;
  };
}

// Filter and search types
export interface PaperFilters {
  categories?: string[];
  is_processed?: boolean;
  is_embedded?: boolean;
  dateFrom?: string;
  dateTo?: string;
  search_query?: string;
}

export interface SortOption {
  field: string;
  direction: 'asc' | 'desc';
}

// Statistics types
export interface PaperStats {
  total_papers: number;
  processed_papers: number;
  embedded_papers: number;
  total_chunks: number;
  categories: Record<string, number>;
  recent_papers: number;
}

// Chat types - Import from chat.ts for consistency
export type { ChatMessage, ChatSession, ChatSessionCreate, ChatMessageRequest, ChatMessageResponse } from './chat';

// Evaluation types
export interface EvaluationResult {
  id: string;
  run_id: string;
  question: string;
  answer: string;
  ground_truth?: string;
  context_precision: number;
  context_recall: number;
  faithfulness: number;
  answer_relevancy: number;
  overall_score: number;
  created_at: string;
}

export interface EvaluationRun {
  id: string;
  name: string;
  description?: string;
  evaluation_type: string;
  overall_score: number;
  total_questions: number;
  completed_questions: number;
  status: 'running' | 'completed' | 'failed';
  started_at: string;
  completed_at?: string;
  results: EvaluationResult[];
}

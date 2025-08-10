export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  contextPapers?: string[];
  retrievedChunks?: string[];
  similarityScores?: number[];
  processingTime?: number;
  tokensUsed?: number;
  hasError?: boolean;
  errorMessage?: string;
  isHelpful?: boolean;
  rating?: number;
}

export interface ChatSession {
  id: string;
  sessionId: string;
  title: string;
  description?: string;
  messageCount: number;
  totalTokens: number;
  totalCost: number;
  isActive: boolean;
  isArchived: boolean;
  modelName?: string;
  temperature: number;
  maxTokens: number;
  systemPrompt?: string;
  contextWindow: number;
  createdAt: string;
  updatedAt: string;
  lastMessageAt?: string;
  messages?: ChatMessage[];
}

export interface ChatSessionCreate {
  title?: string;
  description?: string;
  systemPrompt?: string;
  modelName?: string;
  temperature?: number;
  maxTokens?: number;
}

export interface ChatMessageRequest {
  message: string;
  sessionId?: string;
  contextPapers?: string[];
  modelName?: string;
  temperature?: number;
  maxTokens?: number;
}

export interface ChatMessageResponse {
  messageId: string;
  sessionId: string;
  response: string;
  contextPapers?: string[];
  retrievedChunks?: string[];
  processingTime: number;
  tokensUsed: number;
  contextSummary?: ContextSummary;
}

export interface ContextSummary {
  totalPapers: number;
  totalChunks: number;
  papers: Record<string, PaperInfo>;
  coverage: string;
}

export interface PaperInfo {
  title: string;
  authors: string[];
  chunks: number;
  categories: string[];
}

export interface ChatSuggestion {
  text: string;
  relevance: number;
}

export interface ChatExport {
  content: string;
  filename: string;
}

export interface ChatHistorySearch {
  query: string;
  results: ChatHistoryResult[];
  totalFound: number;
}

export interface ChatHistoryResult {
  messageId: string;
  content: string;
  role: string;
  sessionId?: string;
  sessionTitle?: string;
  createdAt: string;
  relevanceScore: number;
}

export interface WebSocketMessage {
  type: 'message' | 'response' | 'ping' | 'pong' | 'error';
  content?: string;
  contextPapers?: string[];
  modelName?: string;
  temperature?: number;
  maxTokens?: number;
  success?: boolean;
  response?: string;
  retrievedChunks?: string[];
  similarityScores?: number[];
  processingTime?: number;
  tokensUsed?: number;
  contextSummary?: ContextSummary;
  error?: string;
}

export interface ChatSettings {
  modelName: string;
  temperature: number;
  maxTokens: number;
  systemPrompt: string;
  contextWindow: number;
  enableStreaming: boolean;
  enableContextDisplay: boolean;
  enableSuggestions: boolean;
}

export interface ChatMetrics {
  totalMessages: number;
  totalTokens: number;
  totalCost: number;
  averageResponseTime: number;
  userSatisfaction: number;
  contextRelevance: number;
}

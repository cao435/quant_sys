import apiClient from './client';
import {
  ChatSession,
  ChatSessionCreate,
  ChatMessageRequest,
  ChatMessageResponse,
  ChatSuggestion,
  ChatExport,
  ChatHistorySearch
} from '../types/chat';

// Chat Sessions
export const createChatSession = async (data: ChatSessionCreate): Promise<ChatSession> => {
  const response = await apiClient.post('/chat/sessions', data);
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

export const getChatSessions = async (params?: {
  skip?: number;
  limit?: number;
  isActive?: boolean;
}): Promise<ChatSession[]> => {
  const response = await apiClient.get('/chat/sessions', { params });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

export const getChatSession = async (
  sessionId: string,
  includeMessages?: boolean
): Promise<ChatSession> => {
  const response = await apiClient.get(`/chat/sessions/${sessionId}`, {
    params: { include_messages: includeMessages }
  });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

export const deleteChatSession = async (sessionId: string): Promise<void> => {
  await apiClient.delete(`/chat/sessions/${sessionId}`);
};

// Chat Messages
export const sendChatMessage = async (
  sessionId: string,
  data: ChatMessageRequest
): Promise<ChatMessageResponse> => {
  const response = await apiClient.post(`/chat/sessions/${sessionId}/messages`, data);
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

export const getChatMessages = async (
  sessionId: string,
  params?: {
    skip?: number;
    limit?: number;
  }
): Promise<any[]> => {
  const response = await apiClient.get(`/chat/sessions/${sessionId}/messages`, { params });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

// Chat Suggestions
export const getChatSuggestions = async (
  sessionId: string,
  limit?: number
): Promise<{ suggestions: string[] }> => {
  const response = await apiClient.get(`/chat/sessions/${sessionId}/suggestions`, {
    params: { limit }
  });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

// Chat Export
export const exportChatSession = async (
  sessionId: string,
  format: 'json' | 'txt' | 'md' = 'json'
): Promise<ChatExport> => {
  const response = await apiClient.post(`/chat/sessions/${sessionId}/export`, null, {
    params: { format }
  });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

// Chat History Search
export const searchChatHistory = async (
  query: string,
  params?: {
    sessionId?: string;
    limit?: number;
  }
): Promise<ChatHistorySearch> => {
  const response = await apiClient.get('/chat/search/history', {
    params: { query, ...params }
  });
  // Transform backend response to expected format
  const backendData = response.data;
  return backendData;
};

// Message Feedback
export const submitMessageFeedback = async (
  sessionId: string,
  messageId: string,
  data: {
    rating: number;
    feedback?: string;
    isHelpful?: boolean;
  }
): Promise<void> => {
  await apiClient.post(`/chat/sessions/${sessionId}/feedback`, null, {
    params: {
      message_id: messageId,
      ...data
    }
  });
};

// WebSocket connection helper
export const createChatWebSocket = (sessionId: string): WebSocket => {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/chat/ws/${sessionId}`;
  return new WebSocket(wsUrl);
};

// Chat context utilities
export const getContextPapers = async (): Promise<string[]> => {
  // This would typically come from the papers API
  // For now, return empty array
  return [];
};

export const getPaperInfo = async (arxivId: string): Promise<any> => {
  // This would typically come from the papers API
  // For now, return placeholder
  return {
    arxivId,
    title: `Paper ${arxivId}`,
    authors: ['Unknown Author'],
    categories: ['quant-fin']
  };
};

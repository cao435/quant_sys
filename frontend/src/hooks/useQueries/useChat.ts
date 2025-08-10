import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getChatSessions,
  getChatSession,
  getChatMessages,
  getChatSuggestions,
  searchChatHistory
} from '../../api/chat';
import { ChatSession, ChatMessageRequest } from '../../types/chat';

// Chat Sessions
export const useChatSessions = (params?: {
  skip?: number;
  limit?: number;
  isActive?: boolean;
}) => {
  return useQuery({
    queryKey: ['chatSessions', params],
    queryFn: () => getChatSessions(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

export const useChatSession = (
  sessionId: string,
  includeMessages?: boolean
) => {
  return useQuery({
    queryKey: ['chatSession', sessionId, includeMessages],
    queryFn: () => getChatSession(sessionId, includeMessages),
    enabled: !!sessionId,
    staleTime: 2 * 60 * 1000, // 2 minutes
  });
};

export const useChatMessages = (
  sessionId: string,
  params?: {
    skip?: number;
    limit?: number;
  }
) => {
  return useQuery({
    queryKey: ['chatMessages', sessionId, params],
    queryFn: () => getChatMessages(sessionId, params),
    enabled: !!sessionId,
    staleTime: 1 * 60 * 1000, // 1 minute
  });
};

export const useChatSuggestions = (
  sessionId: string,
  limit?: number
) => {
  return useQuery({
    queryKey: ['chatSuggestions', sessionId, limit],
    queryFn: () => getChatSuggestions(sessionId, limit),
    enabled: !!sessionId,
    staleTime: 10 * 60 * 1000, // 10 minutes
  });
};

export const useChatHistorySearch = (
  query: string,
  params?: {
    sessionId?: string;
    limit?: number;
  }
) => {
  return useQuery({
    queryKey: ['chatHistorySearch', query, params],
    queryFn: () => searchChatHistory(query, params),
    enabled: !!query && query.length > 0,
    staleTime: 5 * 60 * 1000, // 5 minutes
  });
};

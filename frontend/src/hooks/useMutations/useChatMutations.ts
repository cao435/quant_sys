import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  createChatSession,
  sendChatMessage,
  deleteChatSession,
  exportChatSession,
  submitMessageFeedback
} from '../../api/chat';
import { ChatSessionCreate, ChatMessageRequest } from '../../types/chat';

export const useCreateChatSession = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: ChatSessionCreate) => createChatSession(data),
    onSuccess: () => {
      // Invalidate and refetch chat sessions
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
};

export const useSendChatMessage = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ sessionId, data }: { sessionId: string; data: ChatMessageRequest }) =>
      sendChatMessage(sessionId, data),
    onSuccess: (data, variables) => {
      // Invalidate and refetch chat messages for the specific session
      queryClient.invalidateQueries({ 
        queryKey: ['chatMessages', variables.sessionId] 
      });
      
      // Invalidate chat session to update message count
      queryClient.invalidateQueries({ 
        queryKey: ['chatSession', variables.sessionId] 
      });
      
      // Invalidate chat sessions list to update last message time
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
};

export const useDeleteChatSession = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (sessionId: string) => deleteChatSession(sessionId),
    onSuccess: (_, sessionId) => {
      // Remove the deleted session from cache
      queryClient.removeQueries({ 
        queryKey: ['chatSession', sessionId] 
      });
      
      // Remove chat messages for the deleted session
      queryClient.removeQueries({ 
        queryKey: ['chatMessages', sessionId] 
      });
      
      // Invalidate and refetch chat sessions list
      queryClient.invalidateQueries({ queryKey: ['chatSessions'] });
    },
  });
};

export const useExportChatSession = () => {
  return useMutation({
    mutationFn: ({ sessionId, format }: { sessionId: string; format: 'json' | 'txt' | 'md' }) =>
      exportChatSession(sessionId, format),
    onSuccess: (data) => {
      // Download the exported file
      if (data.content && data.filename) {
        const blob = new Blob([data.content], { 
          type: 'text/plain;charset=utf-8' 
        });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = data.filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
      }
    },
  });
};

export const useSubmitMessageFeedback = () => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: ({ 
      sessionId, 
      messageId, 
      data 
    }: { 
      sessionId: string; 
      messageId: string; 
      data: { rating: number; feedback?: string; isHelpful?: boolean; } 
    }) => submitMessageFeedback(sessionId, messageId, data),
    onSuccess: (_, variables) => {
      // Invalidate chat messages to reflect feedback updates
      queryClient.invalidateQueries({ 
        queryKey: ['chatMessages', variables.sessionId] 
      });
    },
  });
};

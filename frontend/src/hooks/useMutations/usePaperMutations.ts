import { useMutation, useQueryClient } from '@tanstack/react-query';
import { papersApi } from '../../api/papers';
import { pipelineApi } from '../../api/pipeline';
import { paperKeys } from '../useQueries/usePapers';
import { Paper, ApiResponse } from '../../types';

// Sync papers mutation
export const useSyncPapers = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (maxPapers?: number) => papersApi.syncPapers(maxPapers),
    onSuccess: () => {
      // Invalidate and refetch papers data
      queryClient.invalidateQueries({ queryKey: paperKeys.all });
    },
    onError: (error) => {
      console.error('Failed to sync papers:', error);
    },
  });
};

// Update paper mutation
export const useUpdatePaper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Paper> }) =>
      papersApi.updatePaper(id, data),
    onSuccess: (data, variables) => {
      // Update the specific paper in cache
      queryClient.setQueryData(
        paperKeys.detail(variables.id),
        (old: ApiResponse<Paper> | undefined) => {
          if (old && data.data) {
            return { ...old, data: data.data };
          }
          return old;
        }
      );
      
      // Invalidate lists to refresh
      queryClient.invalidateQueries({ queryKey: paperKeys.lists() });
    },
    onError: (error) => {
      console.error('Failed to update paper:', error);
    },
  });
};

// Delete paper mutation
export const useDeletePaper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: number) => papersApi.deletePaper(id),
    onSuccess: (_, paperId) => {
      // Remove from cache
      queryClient.removeQueries({ queryKey: paperKeys.detail(paperId) });
      
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: paperKeys.lists() });
    },
    onError: (error) => {
      console.error('Failed to delete paper:', error);
    },
  });
};

// Process paper mutation
export const useProcessPaper = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ 
      paperId, 
      options 
    }: { 
      paperId: number; 
      options?: {
        force_reprocess?: boolean;
        include_embeddings?: boolean;
      } 
    }) => pipelineApi.processPaper(paperId, options),
    onSuccess: (data, variables) => {
      // Invalidate paper data to refresh processing status
      queryClient.invalidateQueries({ 
        queryKey: paperKeys.detail(variables.paperId) 
      });
      
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: paperKeys.lists() });
    },
    onError: (error) => {
      console.error('Failed to process paper:', error);
    },
  });
};

// Process multiple papers mutation
export const useProcessMultiplePapers = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ 
      paperIds, 
      options 
    }: { 
      paperIds: number[]; 
      options?: {
        force_reprocess?: boolean;
        include_embeddings?: boolean;
      } 
    }) => pipelineApi.processMultiplePapers(paperIds, options),
    onSuccess: () => {
      // Invalidate all paper data
      queryClient.invalidateQueries({ queryKey: paperKeys.all });
    },
    onError: (error) => {
      console.error('Failed to process papers:', error);
    },
  });
};

// Process unprocessed papers mutation
export const useProcessUnprocessed = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (options?: {
      max_papers?: number;
      force_reprocess?: boolean;
      include_embeddings?: boolean;
    }) => pipelineApi.processUnprocessed(options),
    onSuccess: () => {
      // Invalidate all paper data
      queryClient.invalidateQueries({ queryKey: paperKeys.all });
    },
    onError: (error) => {
      console.error('Failed to process unprocessed papers:', error);
    },
  });
};

// Reset paper processing mutation
export const useResetProcessing = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (paperId: number) => pipelineApi.resetProcessing(paperId),
    onSuccess: (_, paperId) => {
      // Invalidate paper data
      queryClient.invalidateQueries({ 
        queryKey: paperKeys.detail(paperId) 
      });
      
      // Invalidate lists
      queryClient.invalidateQueries({ queryKey: paperKeys.lists() });
    },
    onError: (error) => {
      console.error('Failed to reset processing:', error);
    },
  });
};

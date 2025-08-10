import { useQuery, UseQueryOptions } from '@tanstack/react-query';
import { papersApi, PapersQueryParams } from '../../api/papers';
import { Paper, PaginatedResponse, ApiResponse } from '../../types';

// Query keys
export const paperKeys = {
  all: ['papers'] as const,
  lists: () => [...paperKeys.all, 'list'] as const,
  list: (filters: PapersQueryParams) => [...paperKeys.lists(), filters] as const,
  details: () => [...paperKeys.all, 'detail'] as const,
  detail: (id: number) => [...paperKeys.details(), id] as const,
  stats: () => [...paperKeys.all, 'stats'] as const,
  recent: (days: number) => [...paperKeys.all, 'recent', days] as const,
  category: (category: string) => [...paperKeys.all, 'category', category] as const,
  unprocessed: () => [...paperKeys.all, 'unprocessed'] as const,
  processed: () => [...paperKeys.all, 'processed'] as const,
};

// Get papers with pagination and filtering
export const usePapers = (
  params: PapersQueryParams = {},
  options?: UseQueryOptions<PaginatedResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.list(params),
    queryFn: () => papersApi.getPapers(params),
    staleTime: 5 * 60 * 1000, // 5 minutes
    ...options,
  });
};

// Get single paper by ID
export const usePaper = (
  id: number,
  options?: UseQueryOptions<ApiResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.detail(id),
    queryFn: () => papersApi.getPaper(id),
    enabled: !!id,
    staleTime: 10 * 60 * 1000, // 10 minutes
    ...options,
  });
};

// Get paper by arXiv ID
export const usePaperByArxivId = (
  arxivId: string,
  options?: UseQueryOptions<ApiResponse<Paper>>
) => {
  return useQuery({
    queryKey: [...paperKeys.details(), 'arxiv', arxivId],
    queryFn: () => papersApi.getPaperByArxivId(arxivId),
    enabled: !!arxivId,
    staleTime: 10 * 60 * 1000,
    ...options,
  });
};

// Get paper statistics
export const usePaperStats = (
  options?: UseQueryOptions<ApiResponse<any>>
) => {
  return useQuery({
    queryKey: paperKeys.stats(),
    queryFn: () => papersApi.getPaperStats(),
    staleTime: 2 * 60 * 1000, // 2 minutes
    ...options,
  });
};

// Get recent papers
export const useRecentPapers = (
  days: number = 7,
  options?: UseQueryOptions<PaginatedResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.recent(days),
    queryFn: () => papersApi.getRecentPapers(days),
    staleTime: 5 * 60 * 1000,
    ...options,
  });
};

// Get papers by category
export const usePapersByCategory = (
  category: string,
  options?: UseQueryOptions<PaginatedResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.category(category),
    queryFn: () => papersApi.getPapersByCategory(category),
    enabled: !!category,
    staleTime: 10 * 60 * 1000,
    ...options,
  });
};

// Get unprocessed papers
export const useUnprocessedPapers = (
  options?: UseQueryOptions<PaginatedResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.unprocessed(),
    queryFn: () => papersApi.getUnprocessedPapers(),
    staleTime: 1 * 60 * 1000, // 1 minute
    ...options,
  });
};

// Get processed papers
export const useProcessedPapers = (
  options?: UseQueryOptions<PaginatedResponse<Paper>>
) => {
  return useQuery({
    queryKey: paperKeys.processed(),
    queryFn: () => papersApi.getProcessedPapers(),
    staleTime: 5 * 60 * 1000,
    ...options,
  });
};

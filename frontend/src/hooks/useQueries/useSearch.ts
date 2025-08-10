import { 
  similaritySearch, 
  searchPapers, 
  getSimilarPapers, 
  getCollectionStats, 
  searchByContent, 
  advancedSearch 
} from '../../api/search';
import { useQuery } from '@tanstack/react-query';

export const useSimilaritySearch = (params: { query: string; nResults?: number }) => {
  return useQuery({
    queryKey: ['similaritySearch', params],
    queryFn: () => similaritySearch(params.query, params.nResults),
    enabled: !!params.query,
  });
};

export const useSearchPapers = (params: { query: string; paperIds?: number[]; nResults?: number }) => {
  return useQuery({
    queryKey: ['searchPapers', params],
    queryFn: () => searchPapers(params.query, params.nResults),
    enabled: !!params.query,
  });
};

export const useSimilarPapers = (paperId: string, nResults: number = 5) => {
  return useQuery({
    queryKey: ['similarPapers', paperId, nResults],
    queryFn: () => getSimilarPapers(paperId, nResults),
    enabled: !!paperId,
  });
};

export const useCollectionStats = () => {
  return useQuery({
    queryKey: ['collectionStats'],
    queryFn: () => getCollectionStats(),
  });
};

export const useSearchByContent = (content: string, nResults: number = 0) => {
  return useQuery({
    queryKey: ['searchByContent', content, nResults],
    queryFn: () => searchByContent(content, nResults),
    enabled: !!content,
  });
};

export const useAdvancedSearch = (
  params: {
    query: string;
    categories?: string[];
    authors?: string[];
    dateFrom?: string;
    dateTo?: string;
    nResults?: number;
  },
  options?: {
    enabled?: boolean;
    retry?: number;
  }
) => {
  return useQuery({
    queryKey: ['advancedSearch', params],
    queryFn: () => advancedSearch({
      query: params.query,
      categories: params.categories,
      authors: params.authors,
      date_from: params.dateFrom,
      date_to: params.dateTo,
      n_results: params.nResults,
    }),
    enabled: options?.enabled !== false && !!params.query,
    retry: options?.retry,
  });
};

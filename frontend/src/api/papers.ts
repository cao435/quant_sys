import apiClient from './client';
import { Paper, PaginatedResponse, ApiResponse } from '../types';
import { cleanPapersData, cleanPaperData } from '../utils/dataCleaner';

export interface PapersQueryParams {
  page?: number;
  size?: number;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
  categories?: string[];
  is_processed?: boolean;
  is_embedded?: boolean;
  search?: string;
}

export const papersApi = {
  // Get all papers with pagination and filtering
  async getPapers(params: PapersQueryParams = {}): Promise<PaginatedResponse<Paper>> {
    // Convert frontend pagination params to backend format
    const backendParams: any = { ...params };
    if (params.page && params.size) {
      backendParams.skip = (params.page - 1) * params.size;
      backendParams.limit = params.size;
      delete backendParams.page;
      delete backendParams.size;
    }
    
    // Convert categories array to single category (backend expects single category)
    if (params.categories && params.categories.length > 0) {
      backendParams.category = params.categories[0]; // Use first category for now
      delete backendParams.categories;
    }
    
    const response = await apiClient.get('/papers/', { params: backendParams });
    // Transform backend response to expected format
    const backendData = response.data;
    
    // Clean and normalize paper data
    const cleanedPapers = cleanPapersData(backendData.papers || []);
    
    const pageSize = params.size || 50;
    return {
      success: true,
      data: cleanedPapers,
      total: backendData.total || 0,
      page: Math.floor((backendData.skip || 0) / pageSize) + 1,
      size: pageSize,
      pages: Math.ceil((backendData.total || 0) / pageSize),
      has_next: backendData.has_next || false,
      has_prev: backendData.has_prev || false
    };
  },

  // Get a single paper by ID
  async getPaper(id: number): Promise<ApiResponse<Paper>> {
    const response = await apiClient.get(`/papers/${id}`);
    // Transform backend response to expected format
    const backendData = response.data;
    
    // Clean and normalize paper data
    const cleanedPaper = cleanPaperData(backendData);
    
    return {
      success: true,
      data: cleanedPaper
    };
  },

  // Get paper by arXiv ID
  async getPaperByArxivId(arxivId: string): Promise<ApiResponse<Paper>> {
    const response = await apiClient.get(`/papers/arxiv/${arxivId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    
    // Clean and normalize paper data
    const cleanedPaper = cleanPaperData(backendData);
    
    return {
      success: true,
      data: cleanedPaper
    };
  },

  // Get paper statistics
  async getPaperStats(): Promise<ApiResponse<any>> {
    const response = await apiClient.get('/papers/stats/summary');
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Sync papers from arXiv
  async syncPapers(maxPapers?: number): Promise<ApiResponse<any>> {
    const params = maxPapers ? { max_papers: maxPapers } : {};
    const response = await apiClient.post('/papers/sync', {}, { params });
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Delete a paper
  async deletePaper(id: number): Promise<ApiResponse<any>> {
    const response = await apiClient.delete(`/papers/${id}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Update paper metadata
  async updatePaper(id: number, data: Partial<Paper>): Promise<ApiResponse<Paper>> {
    const response = await apiClient.put(`/papers/${id}`, data);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Get recent papers
  async getRecentPapers(days: number = 7): Promise<PaginatedResponse<Paper>> {
    const response = await apiClient.get('/papers/recent', { 
      params: { days } 
    });
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData.papers || [],
      total: backendData.total || 0,
      page: 1,
      size: backendData.total || 0,
      pages: 1,
      has_next: false,
      has_prev: false
    };
  },

  // Get papers by category
  async getPapersByCategory(category: string): Promise<PaginatedResponse<Paper>> {
    const response = await apiClient.get(`/papers/category/${category}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData.papers || [],
      total: backendData.total || 0,
      page: 1,
      size: backendData.total || 0,
      pages: 1,
      has_next: false,
      has_prev: false
    };
  },

  // Get unprocessed papers
  async getUnprocessedPapers(): Promise<PaginatedResponse<Paper>> {
    const response = await apiClient.get('/papers/unprocessed');
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData.papers || [],
      total: backendData.total || 0,
      page: 1,
      size: backendData.total || 0,
      pages: 1,
      has_next: false,
      has_prev: false
    };
  },

  // Get processed papers
  async getProcessedPapers(): Promise<PaginatedResponse<Paper>> {
    const response = await apiClient.get('/papers/processed');
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData.papers || [],
      total: backendData.total || 0,
      page: 1,
      size: backendData.total || 0,
      pages: 1,
      has_next: false,
      has_prev: false
    };
  }
};

export default papersApi;

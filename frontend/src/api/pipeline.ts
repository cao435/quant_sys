import apiClient from './client';
import { ProcessingStatus, ApiResponse } from '../types';

export const pipelineApi = {
  // Process a single paper
  async processPaper(paperId: number, options?: {
    force_reprocess?: boolean;
    include_embeddings?: boolean;
  }): Promise<ApiResponse<ProcessingStatus>> {
    const response = await apiClient.post(`/pipeline/process/single/${paperId}`, {}, {
      params: options || {}
    });
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Process multiple papers
  async processMultiplePapers(paperIds: number[], options?: {
    force_reprocess?: boolean;
    include_embeddings?: boolean;
  }): Promise<ApiResponse<ProcessingStatus[]>> {
    const response = await apiClient.post('/pipeline/process/batch', {
      paper_ids: paperIds,
      ...options
    });
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Process all unprocessed papers
  async processUnprocessed(options?: {
    max_papers?: number;
    force_reprocess?: boolean;
    include_embeddings?: boolean;
  }): Promise<ApiResponse<any>> {
    const response = await apiClient.post('/pipeline/process/unprocessed', options || {});
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Get processing status
  async getProcessingStatus(paperId: number): Promise<ApiResponse<ProcessingStatus>> {
    const response = await apiClient.get(`/pipeline/status/${paperId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Get pipeline statistics
  async getPipelineStats(): Promise<ApiResponse<any>> {
    const response = await apiClient.get('/pipeline/stats');
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Test embedding generation
  async testEmbedding(text: string): Promise<ApiResponse<any>> {
    const response = await apiClient.post('/pipeline/test/embedding', {}, {
      params: { text }
    });
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Test PDF processing
  async testPdfProcessing(paperId: number): Promise<ApiResponse<any>> {
    const response = await apiClient.post(`/pipeline/test/pdf/${paperId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Test text chunking
  async testTextChunking(paperId: number): Promise<ApiResponse<any>> {
    const response = await apiClient.post(`/pipeline/test/chunking/${paperId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Reset paper processing
  async resetProcessing(paperId: number): Promise<ApiResponse<any>> {
    const response = await apiClient.post(`/pipeline/reset/${paperId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  },

  // Get chunk information
  async getPaperChunks(paperId: number): Promise<ApiResponse<any>> {
    const response = await apiClient.get(`/pipeline/chunks/${paperId}`);
    // Transform backend response to expected format
    const backendData = response.data;
    return {
      success: true,
      data: backendData
    };
  }
};

export default pipelineApi;

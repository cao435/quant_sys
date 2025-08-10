import { SearchResponse, ApiResponse } from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

export const similaritySearch = async (query: string, nResults: number = 10): Promise<SearchResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/similarity?query=${encodeURIComponent(query)}&n_results=${nResults}`);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return backendData;
  } catch (error) {
    console.error('Similarity search error:', error);
    throw error;
  }
};

export const searchPapers = async (query: string, nResults: number = 10): Promise<SearchResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/papers?query=${encodeURIComponent(query)}&n_results=${nResults}`);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return backendData;
  } catch (error) {
    console.error('Search papers error:', error);
    throw error;
  }
};

export const getSimilarPapers = async (paperId: string, nResults: number = 10): Promise<SearchResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/similar/${paperId}?n_results=${nResults}`);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return backendData;
  } catch (error) {
    console.error('Get similar papers error:', error);
    throw error;
  }
};

export const getCollectionStats = async (): Promise<ApiResponse<any>> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/stats`);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return {
      success: true,
      data: backendData
    };
  } catch (error) {
    console.error('Get collection stats error:', error);
    throw error;
  }
};

export const searchByContent = async (content: string, nResults: number = 0): Promise<SearchResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/content`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ content, n_results: nResults }),
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return backendData;
  } catch (error) {
    console.error('Search by content error:', error);
    throw error;
  }
};

export const advancedSearch = async (filters: any): Promise<SearchResponse> => {
  try {
    const response = await fetch(`${API_BASE_URL}/search/advanced`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(filters),
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const backendData = await response.json();
    return backendData;
  } catch (error) {
    console.error('Advanced search error:', error);
    throw error;
  }
};

import { Paper } from '../types';

/**
 * Clean and normalize paper data to ensure consistent types
 */
export function cleanPaperData(paper: any): Paper {
  return {
    ...paper,
    // Ensure authors is always an array
    authors: Array.isArray(paper.authors) 
      ? paper.authors 
      : (paper.authors ? [paper.authors] : []),
    // Ensure categories is always an array
    categories: Array.isArray(paper.categories) 
      ? paper.categories 
      : (paper.categories ? [paper.categories] : []),
    // Ensure other fields have proper defaults
    title: paper.title || `Paper ${paper.arxiv_id}`,
    abstract: paper.abstract || 'No abstract available',
    published_date: paper.published_date || paper.created_at || 'N/A',
    // Ensure boolean fields have proper defaults
    is_downloaded: Boolean(paper.is_downloaded),
    is_processed: Boolean(paper.is_processed),
    is_embedded: Boolean(paper.is_embedded),
    // Ensure numeric fields have proper defaults
    chunk_count: paper.chunk_count || 0,
    word_count: paper.word_count || 0,
    citation_count: paper.citation_count || 0,
    download_count: paper.download_count || 0,
    view_count: paper.view_count || 0
  };
}

/**
 * Clean and normalize an array of papers
 */
export function cleanPapersData(papers: any[]): Paper[] {
  return papers.map(cleanPaperData);
}

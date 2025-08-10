import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Chip,
  IconButton,
  Collapse,
  LinearProgress,
  Alert,
  Paper
} from '@mui/material';
import {
  ContentCopy,
  Visibility
} from '@mui/icons-material';
import { SearchResponse } from '../types';

interface SearchResultsProps {
  searchResponse?: SearchResponse;
  isLoading?: boolean;
  error?: string;
  onViewPaper?: (paperId: number) => void;
  onCopyText?: (text: string) => void;
}

const SearchResults: React.FC<SearchResultsProps> = ({
  searchResponse,
  isLoading,
  error,
  onViewPaper,
  onCopyText
}) => {
  if (isLoading) {
    return (
      <Box>
        <LinearProgress sx={{ mb: 2 }} />
        <Typography variant="body2" color="text.secondary">
          Searching through papers...
        </Typography>
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        {error}
      </Alert>
    );
  }

  if (!searchResponse) {
    return (
      <Box sx={{ textAlign: 'center', py: 4 }}>
        <Typography variant="h6" color="text.secondary">
          Enter a search query to find relevant papers
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          Search by content, keywords, or specific concepts
        </Typography>
      </Box>
    );
  }

  if (!searchResponse.success) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        Search failed: {searchResponse.error}
      </Alert>
    );
  }

  if (searchResponse.results.length === 0) {
    return (
      <Box sx={{ textAlign: 'center', py: 4 }}>
        <Typography variant="h6" color="text.secondary">
          No results found
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
          Try different keywords or adjust your search filters
        </Typography>
      </Box>
    );
  }

  const formatSimilarityScore = (score: number) => {
    return (score * 100).toFixed(1);
  };

  const getSimilarityColor = (score: number) => {
    if (score >= 0.8) return 'success';
    if (score >= 0.6) return 'warning';
    return 'default';
  };

  return (
    <Box>
      {/* Search Summary */}
      <Box sx={{ mb: 3, p: 2, bgcolor: 'grey.50', borderRadius: 1 }}>
        <Typography variant="h6" gutterBottom>
          Search Results
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Found {searchResponse.total_results} relevant chunks for "{searchResponse.query}"
        </Typography>
        {searchResponse.search_time && (
          <Typography variant="caption" color="text.secondary">
            Search completed in {(searchResponse.search_time * 1000).toFixed(0)}ms
          </Typography>
        )}
      </Box>

      {/* Results */}
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        {searchResponse.results.map((result, index) => (
          <Card 
            key={result.id} 
            variant="outlined"
            sx={{ 
              '&:hover': { 
                boxShadow: 2,
                borderColor: 'primary.main'
              }
            }}
          >
            <CardContent>
              {/* Header with Paper Info */}
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
                <Box sx={{ flexGrow: 1 }}>
                  <Typography variant="h6" gutterBottom>
                    {result.metadata.paper_title}
                  </Typography>
                  
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                    <Typography variant="body2" color="primary">
                      arXiv:{result.metadata.arxiv_id}
                    </Typography>
                    {result.metadata.chunk_index !== undefined && (
                      <Chip 
                        label={`Chunk #${result.metadata.chunk_index + 1}`}
                        size="small"
                        variant="outlined"
                      />
                    )}
                    {result.metadata.chunk_type && (
                      <Chip 
                        label={result.metadata.chunk_type}
                        size="small"
                        color="info"
                      />
                    )}
                  </Box>

                  <Typography variant="body2" color="text.secondary" gutterBottom>
                    Authors: {(() => {
                      const authors = result.metadata.paper_authors;
                      if (Array.isArray(authors)) {
                        return authors.map(author => {
                          // Handle Unicode escape sequences
                          if (typeof author === 'string' && author.includes('\\u')) {
                            try {
                              return JSON.parse(`"${author}"`);
                            } catch {
                              return author;
                            }
                          }
                          return author;
                        }).join(', ');
                      }
                      // Handle single author with Unicode
                      if (authors && typeof authors === 'string' && (authors as string).includes('\\u')) {
                        try {
                          return JSON.parse(`"${authors}"`);
                        } catch {
                          return authors;
                        }
                      }
                      return authors || 'Unknown';
                    })()}
                  </Typography>

                  <Box sx={{ display: 'flex', gap: 0.5, mb: 1 }}>
                    {(Array.isArray(result.metadata.paper_categories) 
                      ? result.metadata.paper_categories 
                      : [result.metadata.paper_categories].filter(Boolean)
                    ).map((category) => (
                      <Chip 
                        key={category} 
                        label={category} 
                        size="small"
                        sx={{ fontSize: '0.7rem' }}
                      />
                    ))}
                  </Box>
                </Box>

                <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 1 }}>
                  <Chip
                    icon={<Visibility />}
                    label={`${formatSimilarityScore(result.similarity_score)}% match`}
                    color={getSimilarityColor(result.similarity_score)}
                    size="small"
                  />
                  
                  <Typography variant="caption" color="text.secondary">
                    Rank #{index + 1}
                  </Typography>
                </Box>
              </Box>

              <Collapse in={false} collapsedSize={0}>
                <Box sx={{ mt: 2 }}>
                  <Typography variant="body1" sx={{ mb: 2 }}>
                    Content:
                  </Typography>
                  <Paper elevation={1} sx={{ p: 2, borderRadius: 1 }}>
                    <Typography variant="body1" sx={{ lineHeight: 1.6 }}>
                      {result.text}
                    </Typography>
                  </Paper>
                </Box>
              </Collapse>

              {/* Metadata */}
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mt: 2 }}>
                <Box sx={{ display: 'flex', gap: 1 }}>
                  {result.metadata.word_count && (
                    <Chip 
                      label={`${result.metadata.word_count} words`}
                      size="small"
                      variant="outlined"
                    />
                  )}
                  {result.distance !== undefined && (
                    <Chip 
                      label={`Distance: ${result.distance.toFixed(3)}`}
                      size="small"
                      variant="outlined"
                    />
                  )}
                </Box>

                <Box>
                  <IconButton 
                    size="small"
                    onClick={() => onCopyText?.(result.text)}
                  >
                    <ContentCopy />
                  </IconButton>

                  {result.metadata.paper_id && (
                    <IconButton 
                      size="small"
                      onClick={() => onViewPaper?.(result.metadata.paper_id)}
                    >
                      <Visibility />
                    </IconButton>
                  )}
                </Box>
              </Box>
            </CardContent>
          </Card>
        ))}
      </Box>

      {/* Load More (if applicable) */}
      {searchResponse.results.length > 0 && (
        <Box sx={{ textAlign: 'center', mt: 3 }}>
          <Typography variant="body2" color="text.secondary">
            Showing {searchResponse.results.length} of {searchResponse.total_results} results
          </Typography>
        </Box>
      )}
    </Box>
  );
};

export default SearchResults;

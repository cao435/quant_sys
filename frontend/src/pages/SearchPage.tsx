import React, { useState } from 'react';
import {
  Container,
  Typography,
  Box,
  Alert,
  Snackbar
} from '@mui/material';
import SearchBar, { SearchFilters } from '../components/SearchBar';
import SearchResults from '../components/SearchResults';
import { useAdvancedSearch } from '../hooks/useQueries/useSearch';

const SearchPage: React.FC = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [searchFilters, setSearchFilters] = useState<SearchFilters>({
    categories: [],
    authors: [],
    nResults: 10
  });
  const [hasSearched, setHasSearched] = useState(false);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');

  // Search query with advanced filters
  const {
    data: searchResponse,
    isLoading,
    error,
    refetch
  } = useAdvancedSearch(
    {
      query: searchQuery,
      categories: searchFilters.categories,
      authors: searchFilters.authors,
      dateFrom: searchFilters.dateFrom,
      dateTo: searchFilters.dateTo,
      nResults: searchFilters.nResults
    },
    {
      enabled: hasSearched && !!searchQuery,
      retry: 1
    }
  );

  const handleSearch = (query: string, filters: SearchFilters) => {
    setSearchQuery(query);
    setSearchFilters(filters);
    setHasSearched(true);
    
    // Trigger search manually if already enabled
    if (hasSearched) {
      refetch();
    }
  };

  const handleViewPaper = (paperId: number) => {
    // TODO: Navigate to paper detail page
    console.log('View paper:', paperId);
    setSnackbarMessage(`Navigate to paper ${paperId} (not implemented yet)`);
    setSnackbarOpen(true);
  };

  const handleCopyText = (text: string) => {
    navigator.clipboard.writeText(text).then(() => {
      setSnackbarMessage('Text copied to clipboard');
      setSnackbarOpen(true);
    }).catch(() => {
      setSnackbarMessage('Failed to copy text');
      setSnackbarOpen(true);
    });
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Page Header */}
      <Box sx={{ mb: 4 }}>
        <Typography variant="h3" component="h1" gutterBottom>
          Paper Search
        </Typography>
        <Typography variant="h6" color="text.secondary" gutterBottom>
          Search through paper content using semantic similarity
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Enter keywords, concepts, or questions to find relevant content from academic papers.
          Our AI-powered search understands context and meaning, not just exact word matches.
        </Typography>
      </Box>

      {/* Search Interface */}
      <SearchBar 
        onSearch={handleSearch}
        isLoading={isLoading}
        placeholder="Search for concepts, methodologies, findings, or ask questions..."
      />

      {/* Search Results */}
      <SearchResults
        searchResponse={searchResponse}
        isLoading={isLoading}
        error={error?.message}
        onViewPaper={handleViewPaper}
        onCopyText={handleCopyText}
      />

      {/* Error Handling */}
      {error && (
        <Alert 
          severity="error" 
          sx={{ mt: 2 }}
          onClose={() => window.location.reload()}
        >
          Search error: {error.message}. Click to refresh the page.
        </Alert>
      )}

      {/* Snackbar for notifications */}
      <Snackbar
        open={snackbarOpen}
        autoHideDuration={3000}
        onClose={() => setSnackbarOpen(false)}
        message={snackbarMessage}
      />
    </Container>
  );
};

export default SearchPage;

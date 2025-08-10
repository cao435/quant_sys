import React, { useState } from 'react';
import {
  Container,
  Typography,
  Box,
  Grid,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Button,
  Pagination,
  CircularProgress,
  Alert,
  Fab,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Snackbar
} from '@mui/material';
import {
  Add,
  Refresh,
  PlayArrow
} from '@mui/icons-material';
import PaperCard from '../components/PaperCard';
import { usePapers, usePaperStats } from '../hooks/useQueries/usePapers';
import { 
  useSyncPapers, 
  useProcessPaper, 
  useProcessUnprocessed 
} from '../hooks/useMutations/usePaperMutations';
import { Paper } from '../types';

const ITEMS_PER_PAGE = 12;

const PapersPage: React.FC = () => {
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    categories: [] as string[],
    is_processed: undefined as boolean | undefined,
    is_embedded: undefined as boolean | undefined,
    sort_by: 'created_at',
    sort_order: 'desc' as 'asc' | 'desc'
  });
  const [syncDialogOpen, setSyncDialogOpen] = useState(false);
  const [maxPapers, setMaxPapers] = useState(10);
  const [snackbarOpen, setSnackbarOpen] = useState(false);
  const [snackbarMessage, setSnackbarMessage] = useState('');

  // Queries
  const {
    data: papersResponse,
    isLoading: papersLoading,
    error: papersError,
    refetch: refetchPapers
  } = usePapers({
    page,
    size: ITEMS_PER_PAGE,
    categories: filters.categories.length > 0 ? filters.categories : undefined,
    is_processed: filters.is_processed,
    is_embedded: filters.is_embedded,
    sort_by: filters.sort_by,
    sort_order: filters.sort_order
  });

  const { data: statsResponse } = usePaperStats();

  // Mutations
  const syncMutation = useSyncPapers();
  const processPaperMutation = useProcessPaper();
  const processUnprocessedMutation = useProcessUnprocessed();

  const categories = ['q-fin.PM', 'q-fin.GN', 'q-fin.ST', 'q-fin.CP', 'q-fin.MF'];

  const handleFilterChange = (field: string, value: any) => {
    setFilters({ ...filters, [field]: value });
    setPage(1); // Reset to first page when filters change
  };

  const handleSyncPapers = async () => {
    try {
      await syncMutation.mutateAsync(maxPapers);
      setSnackbarMessage(`Successfully synced up to ${maxPapers} papers`);
      setSnackbarOpen(true);
      setSyncDialogOpen(false);
      refetchPapers();
    } catch (error) {
      setSnackbarMessage('Failed to sync papers');
      setSnackbarOpen(true);
    }
  };

  const handleProcessPaper = async (paperId: number) => {
    try {
      await processPaperMutation.mutateAsync({ 
        paperId, 
        options: { include_embeddings: true } 
      });
      setSnackbarMessage('Paper processing started');
      setSnackbarOpen(true);
    } catch (error) {
      setSnackbarMessage('Failed to start processing');
      setSnackbarOpen(true);
    }
  };

  const handleProcessUnprocessed = async () => {
    try {
      await processUnprocessedMutation.mutateAsync({ 
        max_papers: 5,
        include_embeddings: true 
      });
      setSnackbarMessage('Started processing unprocessed papers');
      setSnackbarOpen(true);
    } catch (error) {
      setSnackbarMessage('Failed to start bulk processing');
      setSnackbarOpen(true);
    }
  };

  const handleViewDetails = (paper: Paper) => {
    // TODO: Navigate to paper detail page
    console.log('View details for paper:', paper.id);
    setSnackbarMessage(`Paper details view (not implemented yet)`);
    setSnackbarOpen(true);
  };

  const handleSimilarPapers = (paperId: number) => {
    // TODO: Navigate to similar papers view
    console.log('Find similar papers for:', paperId);
    setSnackbarMessage(`Similar papers search (not implemented yet)`);
    setSnackbarOpen(true);
  };

  const totalPages = papersResponse?.pages || 1;
  const papers = papersResponse?.data || [];
  const stats = statsResponse?.data;

  // Debug information
  console.log('Papers Response:', papersResponse);
  console.log('Papers:', papers);
  console.log('Total Pages:', totalPages);
  console.log('Stats:', stats);

  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      {/* Header */}
      <Box sx={{ mb: 4 }}>
        <Typography variant="h3" component="h1" gutterBottom>
          Papers Library
        </Typography>
        
        {/* Statistics */}
        {stats && (
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <Chip label={`${stats.total_papers} Total`} color="primary" />
            <Chip label={`${stats.processed_papers} Processed`} color="success" />
            <Chip label={`${stats.embedded_papers} Ready for Search`} color="info" />
            <Chip label={`${stats.total_chunks} Chunks`} variant="outlined" />
          </Box>
        )}
      </Box>

      {/* Controls */}
      <Box sx={{ mb: 3 }}>
        <Grid container spacing={2} alignItems="center">
          {/* Filters */}
          <Grid size={{ xs: 12, md: 3 }}>
            <FormControl fullWidth size="small">
              <InputLabel>Categories</InputLabel>
              <Select
                multiple
                value={filters.categories}
                onChange={(e) => handleFilterChange('categories', e.target.value)}
                label="Categories"
                renderValue={(selected) => (
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
                    {selected.map((value) => (
                      <Chip key={value} label={value} size="small" />
                    ))}
                  </Box>
                )}
              >
                {categories.map((category) => (
                  <MenuItem key={category} value={category}>
                    {category}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>

          <Grid size={{ xs: 12, md: 2 }}>
            <FormControl fullWidth size="small">
              <InputLabel>Status</InputLabel>
              <Select
                value={filters.is_processed === undefined ? '' : filters.is_processed}
                onChange={(e) => handleFilterChange('is_processed', 
                  e.target.value === '' ? undefined : e.target.value === 'true'
                )}
                label="Status"
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="true">Processed</MenuItem>
                <MenuItem value="false">Unprocessed</MenuItem>
              </Select>
            </FormControl>
          </Grid>

          <Grid size={{ xs: 12, md: 2 }}>
            <FormControl fullWidth size="small">
              <InputLabel>Search Ready</InputLabel>
              <Select
                value={filters.is_embedded === undefined ? '' : filters.is_embedded}
                onChange={(e) => handleFilterChange('is_embedded', 
                  e.target.value === '' ? undefined : e.target.value === 'true'
                )}
                label="Search Ready"
              >
                <MenuItem value="">All</MenuItem>
                <MenuItem value="true">Yes</MenuItem>
                <MenuItem value="false">No</MenuItem>
              </Select>
            </FormControl>
          </Grid>

          <Grid size={{ xs: 12, md: 2 }}>
            <FormControl fullWidth size="small">
              <InputLabel>Sort By</InputLabel>
              <Select
                value={filters.sort_by}
                onChange={(e) => handleFilterChange('sort_by', e.target.value)}
                label="Sort By"
              >
                <MenuItem value="created_at">Date Added</MenuItem>
                <MenuItem value="published_date">Published Date</MenuItem>
                <MenuItem value="title">Title</MenuItem>
                <MenuItem value="word_count">Word Count</MenuItem>
              </Select>
            </FormControl>
          </Grid>

          {/* Action Buttons */}
          <Grid size={{ xs: 12, md: 3 }}>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <Button
                variant="outlined"
                startIcon={<Refresh />}
                onClick={() => refetchPapers()}
                disabled={papersLoading}
              >
                Refresh
              </Button>
              
              <Button
                variant="contained"
                startIcon={<PlayArrow />}
                onClick={handleProcessUnprocessed}
                disabled={processUnprocessedMutation.isPending}
              >
                Process
              </Button>
            </Box>
          </Grid>
        </Grid>
      </Box>

      {/* Loading State */}
      {papersLoading && (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
          <CircularProgress />
        </Box>
      )}

      {/* Error State */}
      {papersError && (
        <Alert severity="error" sx={{ mb: 3 }}>
          Failed to load papers: {papersError.message}
        </Alert>
      )}

      {/* Papers Grid */}
      {papers.length > 0 && (
        <>
          <Grid container spacing={3}>
            {papers.map((paper) => (
              <Grid size={{ xs: 12, sm: 6, md: 4 }} key={paper.id}>
                <PaperCard
                  paper={paper}
                  onViewDetails={handleViewDetails}
                  onProcess={handleProcessPaper}
                  onSimilarPapers={handleSimilarPapers}
                  isProcessing={processPaperMutation.isPending}
                />
              </Grid>
            ))}
          </Grid>

          {/* Pagination */}
          <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
            <Pagination
              count={totalPages}
              page={page}
              onChange={(_, value) => setPage(value)}
              color="primary"
              size="large"
            />
          </Box>
        </>
      )}

      {/* Empty State */}
      {!papersLoading && papers.length === 0 && (
        <Box sx={{ textAlign: 'center', py: 8 }}>
          <Typography variant="h5" color="text.secondary" gutterBottom>
            No papers found
          </Typography>
          <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
            Try adjusting your filters or sync new papers from arXiv
          </Typography>
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={() => setSyncDialogOpen(true)}
          >
            Sync Papers
          </Button>
        </Box>
      )}

      {/* Floating Action Button */}
      <Fab
        color="primary"
        aria-label="sync papers"
        sx={{ position: 'fixed', bottom: 16, right: 16 }}
        onClick={() => setSyncDialogOpen(true)}
      >
        <Add />
      </Fab>

      {/* Sync Dialog */}
      <Dialog open={syncDialogOpen} onClose={() => setSyncDialogOpen(false)}>
        <DialogTitle>Sync Papers from arXiv</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Maximum Papers to Sync"
            type="number"
            fullWidth
            variant="outlined"
            value={maxPapers}
            onChange={(e) => setMaxPapers(Number(e.target.value))}
            inputProps={{ min: 1, max: 100 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSyncDialogOpen(false)}>Cancel</Button>
          <Button 
            onClick={handleSyncPapers}
            disabled={syncMutation.isPending}
            variant="contained"
          >
            {syncMutation.isPending ? 'Syncing...' : 'Sync Papers'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar */}
      <Snackbar
        open={snackbarOpen}
        autoHideDuration={4000}
        onClose={() => setSnackbarOpen(false)}
        message={snackbarMessage}
      />
    </Container>
  );
};

export default PapersPage;

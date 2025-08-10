import React, { useState } from 'react';
import {
  Box,
  TextField,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  OutlinedInput,
  Collapse,
  IconButton,
  Typography,
  Slider,
  Paper
} from '@mui/material';
import {
  Search,
  FilterList,
  Clear,
  ExpandMore,
  ExpandLess
} from '@mui/icons-material';

interface SearchBarProps {
  onSearch: (query: string, filters: SearchFilters) => void;
  isLoading?: boolean;
  placeholder?: string;
}

export interface SearchFilters {
  categories: string[];
  authors: string[];
  dateFrom?: string;
  dateTo?: string;
  nResults: number;
}

const categories = [
  'q-fin.PM', // Portfolio Management
  'q-fin.GN', // General Finance
  'q-fin.ST', // Statistical Finance
  'q-fin.CP', // Computational Finance
  'q-fin.MF', // Mathematical Finance
  'q-fin.PR', // Pricing of Securities
  'q-fin.RM', // Risk Management
  'q-fin.TR', // Trading and Market Microstructure
];

const SearchBar: React.FC<SearchBarProps> = ({
  onSearch,
  isLoading = false,
  placeholder = "Search papers by content, title, or keywords..."
}) => {
  const [query, setQuery] = useState('');
  const [filters, setFilters] = useState<SearchFilters>({
    categories: [],
    authors: [],
    nResults: 10
  });
  const [showFilters, setShowFilters] = useState(false);
  const [authorInput, setAuthorInput] = useState('');

  const handleSearch = () => {
    if (query.trim()) {
      onSearch(query, filters);
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter') {
      handleSearch();
    }
  };

  const handleCategoryChange = (event: any) => {
    setFilters({
      ...filters,
      categories: event.target.value
    });
  };

  const handleAddAuthor = () => {
    if (authorInput.trim() && !filters.authors.includes(authorInput.trim())) {
      setFilters({
        ...filters,
        authors: [...filters.authors, authorInput.trim()]
      });
      setAuthorInput('');
    }
  };

  const handleRemoveAuthor = (author: string) => {
    setFilters({
      ...filters,
      authors: filters.authors.filter(a => a !== author)
    });
  };

  const handleClearFilters = () => {
    setFilters({
      categories: [],
      authors: [],
      dateFrom: undefined,
      dateTo: undefined,
      nResults: 10
    });
    setAuthorInput('');
  };

  const hasActiveFilters = filters.categories.length > 0 || 
                          filters.authors.length > 0 || 
                          filters.dateFrom || 
                          filters.dateTo ||
                          filters.nResults !== 10;

  return (
    <Paper elevation={2} sx={{ p: 2, mb: 3 }}>
      {/* Main Search Bar */}
      <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
        <TextField
          fullWidth
          placeholder={placeholder}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyPress={handleKeyPress}
          InputProps={{
            startAdornment: <Search sx={{ mr: 1, color: 'action.active' }} />
          }}
          variant="outlined"
        />
        
        <Button
          variant="contained"
          onClick={handleSearch}
          disabled={!query.trim() || isLoading}
          sx={{ minWidth: 100 }}
        >
          {isLoading ? 'Searching...' : 'Search'}
        </Button>
        
        <IconButton
          onClick={() => setShowFilters(!showFilters)}
          color={hasActiveFilters ? 'primary' : 'default'}
        >
          <FilterList />
          {showFilters ? <ExpandLess /> : <ExpandMore />}
        </IconButton>
      </Box>

      {/* Filter Controls */}
      <Collapse in={showFilters}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          
          {/* Categories Filter */}
          <FormControl fullWidth>
            <InputLabel>Categories</InputLabel>
            <Select
              multiple
              value={filters.categories}
              onChange={handleCategoryChange}
              input={<OutlinedInput label="Categories" />}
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

          {/* Authors Filter */}
          <Box>
            <Typography variant="subtitle2" gutterBottom>
              Authors
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, mb: 1 }}>
              <TextField
                size="small"
                placeholder="Add author name"
                value={authorInput}
                onChange={(e) => setAuthorInput(e.target.value)}
                onKeyPress={(e) => {
                  if (e.key === 'Enter') {
                    handleAddAuthor();
                  }
                }}
              />
              <Button 
                size="small" 
                onClick={handleAddAuthor}
                disabled={!authorInput.trim()}
              >
                Add
              </Button>
            </Box>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
              {filters.authors.map((author) => (
                <Chip
                  key={author}
                  label={author}
                  onDelete={() => handleRemoveAuthor(author)}
                  size="small"
                />
              ))}
            </Box>
          </Box>

          {/* Date Range */}
          <Box sx={{ display: 'flex', gap: 2 }}>
            <TextField
              type="date"
              label="From Date"
              value={filters.dateFrom || ''}
              onChange={(e) => setFilters({...filters, dateFrom: e.target.value})}
              InputLabelProps={{ shrink: true }}
              size="small"
            />
            <TextField
              type="date"
              label="To Date"
              value={filters.dateTo || ''}
              onChange={(e) => setFilters({...filters, dateTo: e.target.value})}
              InputLabelProps={{ shrink: true }}
              size="small"
            />
          </Box>

          {/* Number of Results */}
          <Box>
            <Typography variant="subtitle2" gutterBottom>
              Number of Results: {filters.nResults}
            </Typography>
            <Slider
              value={filters.nResults}
              onChange={(_, value) => setFilters({...filters, nResults: value as number})}
              min={5}
              max={50}
              step={5}
              marks
              valueLabelDisplay="auto"
            />
          </Box>

          {/* Clear Filters */}
          <Box sx={{ display: 'flex', justifyContent: 'flex-end' }}>
            <Button 
              startIcon={<Clear />}
              onClick={handleClearFilters}
              disabled={!hasActiveFilters}
            >
              Clear Filters
            </Button>
          </Box>
        </Box>
      </Collapse>
    </Paper>
  );
};

export default SearchBar;

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import { CssBaseline, AppBar, Toolbar, Typography, Button, Box, Container } from '@mui/material';
import { Search, LibraryBooks, Assessment } from '@mui/icons-material';
import SearchPage from './pages/SearchPage';
import PapersPage from './pages/PapersPage';
import './App.css';

// Create a query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

// Create a custom theme
const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
    background: {
      default: '#f5f5f5',
    },
  },
  typography: {
    h3: {
      fontWeight: 600,
    },
    h6: {
      fontWeight: 500,
    },
  },
  components: {
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          textTransform: 'none',
          fontWeight: 500,
        },
      },
    },
  },
});

// Navigation component
const Navigation: React.FC = () => {
  const [currentPath, setCurrentPath] = React.useState(window.location.pathname);

  React.useEffect(() => {
    const handleLocationChange = () => {
      setCurrentPath(window.location.pathname);
    };

    window.addEventListener('popstate', handleLocationChange);
    return () => window.removeEventListener('popstate', handleLocationChange);
  }, []);

  const navigate = (path: string) => {
    window.history.pushState(null, '', path);
    setCurrentPath(path);
    window.dispatchEvent(new PopStateEvent('popstate'));
  };

  return (
    <AppBar position="static" elevation={2}>
      <Container maxWidth="xl">
        <Toolbar>
          <Typography 
            variant="h6" 
            component="div" 
            sx={{ flexGrow: 1, fontWeight: 600 }}
          >
            📚 Quant Portfolio Papers
          </Typography>
          
          <Box sx={{ display: 'flex', gap: 1 }}>
            <Button
              color="inherit"
              startIcon={<Search />}
              onClick={() => navigate('/search')}
              variant={currentPath === '/search' ? 'outlined' : 'text'}
              sx={{ 
                color: 'white',
                borderColor: currentPath === '/search' ? 'white' : 'transparent'
              }}
            >
              Search
            </Button>
            
            <Button
              color="inherit"
              startIcon={<LibraryBooks />}
              onClick={() => navigate('/papers')}
              variant={currentPath === '/papers' ? 'outlined' : 'text'}
              sx={{ 
                color: 'white',
                borderColor: currentPath === '/papers' ? 'white' : 'transparent'
              }}
            >
              Papers
            </Button>
            
            <Button
              color="inherit"
              startIcon={<Assessment />}
              onClick={() => navigate('/evaluation')}
              variant={currentPath === '/evaluation' ? 'outlined' : 'text'}
              sx={{ 
                color: 'white',
                borderColor: currentPath === '/evaluation' ? 'white' : 'transparent'
              }}
              disabled
            >
              Evaluation
            </Button>
          </Box>
        </Toolbar>
      </Container>
    </AppBar>
  );
};

// Main App component
function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
            <Navigation />
            
            <main>
              <Routes>
                <Route path="/" element={<Navigate to="/search" replace />} />
                <Route path="/search" element={<SearchPage />} />
                <Route path="/papers" element={<PapersPage />} />
                <Route path="/evaluation" element={
                  <Container maxWidth="lg" sx={{ py: 4 }}>
                    <Typography variant="h4" gutterBottom>
                      📊 RAGAs Evaluation
                    </Typography>
                    <Typography variant="body1" color="text.secondary">
                      Evaluation module coming soon...
                    </Typography>
                  </Container>
                } />
                <Route path="*" element={<Navigate to="/search" replace />} />
              </Routes>
            </main>
          </Box>
        </Router>
      </ThemeProvider>
    </QueryClientProvider>
  );
}

export default App;
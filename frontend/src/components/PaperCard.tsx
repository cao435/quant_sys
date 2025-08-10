import React from 'react';
import {
  Card,
  CardContent,
  CardActions,
  Typography,
  Chip,
  Button,
  Box,
  IconButton,
  Tooltip,
  LinearProgress
} from '@mui/material';
import {
  OpenInNew,
  Download,
  AutoFixHigh,
  CheckCircle,
  Error,
  SmartToy
} from '@mui/icons-material';
import { Paper } from '../types';

interface PaperCardProps {
  paper: Paper;
  onViewDetails?: (paper: Paper) => void;
  onProcess?: (paperId: number) => void;
  onSimilarPapers?: (paperId: number) => void;
  isProcessing?: boolean;
}

const PaperCard: React.FC<PaperCardProps> = ({
  paper,
  onViewDetails,
  onProcess,
  onSimilarPapers,
  isProcessing = false
}) => {
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString();
  };

  const getStatusColor = () => {
    if (paper.processing_error) return 'error';
    if (paper.is_embedded) return 'success';
    if (paper.is_processed) return 'info';
    if (paper.is_downloaded) return 'warning';
    return 'default';
  };

  const getStatusIcon = () => {
    if (paper.processing_error) return <Error />;
    if (paper.is_embedded) return <CheckCircle />;
    if (paper.is_processed) return <AutoFixHigh />;
    return null;
  };

  const getStatusText = () => {
    if (paper.processing_error) return 'Error';
    if (paper.is_embedded) return 'Ready';
    if (paper.is_processed) return 'Processed';
    if (paper.is_downloaded) return 'Downloaded';
    return 'Not processed';
  };

  return (
    <Card 
      sx={{ 
        height: '100%', 
        display: 'flex', 
        flexDirection: 'column',
        '&:hover': {
          boxShadow: 4,
          transform: 'translateY(-2px)',
          transition: 'all 0.2s ease-in-out'
        }
      }}
    >
      {isProcessing && <LinearProgress />}
      
      <CardContent sx={{ flexGrow: 1 }}>
        {/* Title */}
        <Typography 
          variant="h6" 
          component="h2" 
          gutterBottom
          sx={{ 
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            textOverflow: 'ellipsis'
          }}
        >
          {paper.title}
        </Typography>

        {/* arXiv ID */}
        <Typography variant="body2" color="primary" gutterBottom>
          arXiv:{paper.arxiv_id}
        </Typography>

        {/* Authors */}
        <Typography 
          variant="body2" 
          color="text.secondary" 
          gutterBottom
          sx={{ 
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden'
          }}
        >
          {Array.isArray(paper.authors) ? paper.authors.join(', ') : paper.authors || 'No authors listed'}
        </Typography>

        {/* Abstract */}
        <Typography 
          variant="body2" 
          gutterBottom
          sx={{ 
            display: '-webkit-box',
            WebkitLineClamp: 3,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            mt: 1
          }}
        >
          {paper.abstract || 'No abstract available'}
        </Typography>

        {/* Categories */}
        <Box sx={{ mb: 1, mt: 1 }}>
          {Array.isArray(paper.categories) && paper.categories.slice(0, 3).map((category) => (
            <Chip 
              key={category} 
              label={category} 
              size="small" 
              sx={{ mr: 0.5, mb: 0.5 }}
            />
          ))}
          {Array.isArray(paper.categories) && paper.categories.length > 3 && (
            <Chip 
              label={`+${paper.categories.length - 3} more`}
              size="small"
              variant="outlined"
              sx={{ mr: 0.5, mb: 0.5 }}
            />
          )}
        </Box>

        {/* Status and Metadata */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 1 }}>
          <Chip
            icon={getStatusIcon() || undefined}
            label={getStatusText()}
            color={getStatusColor()}
            size="small"
          />
          
          {paper.word_count && (
            <Chip 
              label={`${paper.word_count.toLocaleString()} words`}
              size="small"
              variant="outlined"
            />
          )}
          
          {paper.chunk_count && (
            <Chip 
              label={`${paper.chunk_count} chunks`}
              size="small"
              variant="outlined"
            />
          )}
        </Box>

        {/* Published Date */}
        <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
          Published: {formatDate(paper.published_date)}
        </Typography>

        {/* Error Message */}
        {paper.processing_error && (
          <Typography 
            variant="caption" 
            color="error" 
            sx={{ 
              mt: 1, 
              display: 'block',
              p: 1,
              bgcolor: 'error.lighter',
              borderRadius: 1
            }}
          >
            Error: {paper.processing_error}
          </Typography>
        )}
      </CardContent>

      <CardActions sx={{ justifyContent: 'space-between', px: 2, pb: 2 }}>
        <Box>
          <Button 
            size="small" 
            onClick={() => onViewDetails?.(paper)}
          >
            Details
          </Button>
          
          {paper.is_embedded && onSimilarPapers && (
            <Button 
              size="small" 
              startIcon={<SmartToy />}
              onClick={() => onSimilarPapers(paper.id)}
            >
              Similar
            </Button>
          )}
        </Box>

        <Box>
          {!paper.is_processed && onProcess && (
            <Tooltip title="Process this paper">
              <IconButton 
                size="small" 
                onClick={() => onProcess(paper.id)}
                disabled={isProcessing}
              >
                <AutoFixHigh />
              </IconButton>
            </Tooltip>
          )}

          {paper.arxiv_url && (
            <Tooltip title="View on arXiv">
              <IconButton 
                size="small" 
                onClick={() => window.open(paper.arxiv_url, '_blank')}
              >
                <OpenInNew />
              </IconButton>
            </Tooltip>
          )}

          {paper.pdf_url && (
            <Tooltip title="Download PDF">
              <IconButton 
                size="small" 
                onClick={() => window.open(paper.pdf_url, '_blank')}
              >
                <Download />
              </IconButton>
            </Tooltip>
          )}
        </Box>
      </CardActions>
    </Card>
  );
};

export default PaperCard;

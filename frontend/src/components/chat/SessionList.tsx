import React, { useState } from 'react';
import {
  Box,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Typography,
  Divider,
  Chip,
  Tooltip,
  Menu,
  MenuItem,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  FormControl,
  InputLabel,
  Select,
  SelectChangeEvent
} from '@mui/material';
import {
  Add as AddIcon,
  MoreVert as MoreVertIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  Archive as ArchiveIcon,
  Download as DownloadIcon,
  Chat as ChatIcon
} from '@mui/icons-material';
import { formatDistanceToNow } from 'date-fns';
import { ChatSession } from '../../types/chat';
import { useDeleteChatSession, useExportChatSession } from '../../hooks/useMutations/useChatMutations';

interface SessionListProps {
  sessions: ChatSession[];
  selectedSession: ChatSession | null;
  onSessionSelect: (session: ChatSession) => void;
  onNewSession: () => void;
}

const SessionList: React.FC<SessionListProps> = ({
  sessions,
  selectedSession,
  onSessionSelect,
  onNewSession
}) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedSessionForMenu, setSelectedSessionForMenu] = useState<ChatSession | null>(null);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editForm, setEditForm] = useState({ title: '', description: '' });
  
  const deleteSession = useDeleteChatSession();
  const exportSession = useExportChatSession();
  
  const handleMenuOpen = (event: React.MouseEvent<HTMLElement>, session: ChatSession) => {
    setAnchorEl(event.currentTarget);
    setSelectedSessionForMenu(session);
  };
  
  const handleMenuClose = () => {
    setAnchorEl(null);
    setSelectedSessionForMenu(null);
  };
  
  const handleEditSession = () => {
    if (selectedSessionForMenu) {
      setEditForm({
        title: selectedSessionForMenu.title,
        description: selectedSessionForMenu.description || ''
      });
      setEditDialogOpen(true);
    }
    handleMenuClose();
  };
  
  const handleDeleteSession = () => {
    if (selectedSessionForMenu) {
      deleteSession.mutate(selectedSessionForMenu.sessionId);
    }
    handleMenuClose();
  };
  
  const handleExportSession = (format: 'json' | 'txt' | 'md') => {
    if (selectedSessionForMenu) {
      exportSession.mutate({ sessionId: selectedSessionForMenu.sessionId, format });
    }
    handleMenuClose();
  };
  
  const handleEditSave = () => {
    // TODO: Implement edit session API call
    setEditDialogOpen(false);
  };
  
  const formatLastMessageTime = (lastMessageAt?: string) => {
    if (!lastMessageAt) return 'No messages';
    return formatDistanceToNow(new Date(lastMessageAt), { addSuffix: true });
  };
  
  const getSessionIcon = (session: ChatSession) => {
    if (session.messageCount === 0) return '💬';
    if (session.messageCount < 5) return '💭';
    if (session.messageCount < 20) return '💬';
    return '🗨️';
  };
  
  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="h6" fontWeight={600}>
            Chat Sessions
          </Typography>
          <Tooltip title="New Session">
            <IconButton 
              color="primary" 
              onClick={onNewSession}
              size="small"
            >
              <AddIcon />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>
      
      {/* Sessions List */}
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        {sessions.length === 0 ? (
          <Box sx={{ p: 3, textAlign: 'center' }}>
            <ChatIcon sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
            <Typography variant="body2" color="text.secondary">
              No chat sessions yet
            </Typography>
            <Button 
              variant="outlined" 
              size="small" 
              onClick={onNewSession}
              sx={{ mt: 2 }}
            >
              Create First Session
            </Button>
          </Box>
        ) : (
          <List sx={{ p: 0 }}>
            {sessions.map((session, index) => (
              <React.Fragment key={session.sessionId}>
                <ListItem 
                  disablePadding
                  sx={{ 
                    backgroundColor: selectedSession?.sessionId === session.sessionId 
                      ? 'action.selected' 
                      : 'transparent'
                  }}
                >
                  <ListItemButton
                    onClick={() => onSessionSelect(session)}
                    sx={{ py: 1.5 }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
                      <Typography sx={{ fontSize: '1.2rem', mr: 1 }}>
                        {getSessionIcon(session)}
                      </Typography>
                      
                      <Box sx={{ flex: 1, minWidth: 0 }}>
                        <ListItemText
                          primary={
                            <Typography 
                              variant="body2" 
                              fontWeight={500}
                              noWrap
                              sx={{ maxWidth: '100%' }}
                            >
                              {session.title}
                            </Typography>
                          }
                          secondary={
                            <Box>
                              <Typography variant="caption" color="text.secondary" noWrap>
                                {formatLastMessageTime(session.lastMessageAt)}
                              </Typography>
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 0.5 }}>
                                <Chip 
                                  label={`${session.messageCount} messages`} 
                                  size="small" 
                                  variant="outlined"
                                  sx={{ height: 20, fontSize: '0.7rem' }}
                                />
                                {session.modelName && (
                                  <Chip 
                                    label={session.modelName} 
                                    size="small" 
                                    variant="outlined"
                                    sx={{ height: 20, fontSize: '0.7rem' }}
                                  />
                                )}
                              </Box>
                            </Box>
                          }
                        />
                      </Box>
                      
                      <ListItemSecondaryAction>
                        <IconButton
                          edge="end"
                          size="small"
                          onClick={(e) => handleMenuOpen(e, session)}
                        >
                          <MoreVertIcon fontSize="small" />
                        </IconButton>
                      </ListItemSecondaryAction>
                    </Box>
                  </ListItemButton>
                </ListItem>
                
                {index < sessions.length - 1 && <Divider />}
              </React.Fragment>
            ))}
          </List>
        )}
      </Box>
      
      {/* Session Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
      >
        <MenuItem onClick={handleEditSession}>
          <EditIcon sx={{ mr: 1 }} fontSize="small" />
          Edit Session
        </MenuItem>
        <MenuItem onClick={() => handleExportSession('json')}>
          <DownloadIcon sx={{ mr: 1 }} fontSize="small" />
          Export as JSON
        </MenuItem>
        <MenuItem onClick={() => handleExportSession('txt')}>
          <DownloadIcon sx={{ mr: 1 }} fontSize="small" />
          Export as TXT
        </MenuItem>
        <MenuItem onClick={() => handleExportSession('md')}>
          <DownloadIcon sx={{ mr: 1 }} fontSize="small" />
          Export as Markdown
        </MenuItem>
        <Divider />
        <MenuItem onClick={handleDeleteSession} sx={{ color: 'error.main' }}>
          <DeleteIcon sx={{ mr: 1 }} fontSize="small" />
          Delete Session
        </MenuItem>
      </Menu>
      
      {/* Edit Session Dialog */}
      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Chat Session</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Session Title"
            fullWidth
            variant="outlined"
            value={editForm.title}
            onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
            sx={{ mb: 2 }}
          />
          <TextField
            margin="dense"
            label="Description (Optional)"
            fullWidth
            variant="outlined"
            multiline
            rows={3}
            value={editForm.description}
            onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleEditSave} variant="contained">Save</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default SessionList;

import React, { useState, useEffect } from 'react';
import {
  Box,
  Container,
  Grid,
  Paper,
  Typography,
  useTheme,
  useMediaQuery
} from '@mui/material';
import { Chat as ChatIcon } from '@mui/icons-material';
import SessionList from '../components/chat/SessionList';
import ChatWindow from '../components/chat/ChatWindow';
import NewSession from '../components/chat/NewSession';
import { useChatSessions } from '../hooks/useQueries/useChat';
import { ChatSession } from '../types/chat';

const ChatPage: React.FC = () => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  
  const [selectedSession, setSelectedSession] = useState<ChatSession | null>(null);
  const [showNewSession, setShowNewSession] = useState(false);
  
  const { data: sessions = [], isLoading, error } = useChatSessions({ isActive: true });
  
  // Auto-select first session if available
  useEffect(() => {
    if (sessions.length > 0 && !selectedSession) {
      setSelectedSession(sessions[0]);
    }
  }, [sessions, selectedSession]);
  
  const handleSessionSelect = (session: ChatSession) => {
    setSelectedSession(session);
    setShowNewSession(false);
  };
  
  const handleNewSession = () => {
    setShowNewSession(true);
    setSelectedSession(null);
  };
  
  const handleSessionCreated = (session: ChatSession) => {
    setSelectedSession(session);
    setShowNewSession(false);
  };
  
  const handleBackToSessions = () => {
    setShowNewSession(false);
    setSelectedSession(null);
  };
  
  if (isLoading) {
    return (
      <Container maxWidth="xl" sx={{ py: 4 }}>
        <Typography>Loading chat sessions...</Typography>
      </Container>
    );
  }
  
  if (error) {
    return (
      <Container maxWidth="xl" sx={{ py: 4 }}>
        <Typography color="error">
          Error loading chat sessions: {error.message}
        </Typography>
      </Container>
    );
  }
  
  return (
    <Container maxWidth="xl" sx={{ py: 2, height: 'calc(100vh - 120px)' }}>
      <Grid container spacing={2} sx={{ height: '100%' }}>
        {/* Left Sidebar - Session List */}
        <Grid size={{ xs: 12, md: 4, lg: 3 }}>
          <Paper 
            elevation={2} 
            sx={{ 
              height: '100%', 
              display: 'flex', 
              flexDirection: 'column',
              overflow: 'hidden'
            }}
          >
            {showNewSession ? (
              <NewSession 
                onSessionCreated={handleSessionCreated}
                onCancel={handleBackToSessions}
              />
            ) : (
              <SessionList
                sessions={sessions}
                selectedSession={selectedSession}
                onSessionSelect={handleSessionSelect}
                onNewSession={handleNewSession}
              />
            )}
          </Paper>
        </Grid>
        
        {/* Right Side - Chat Window or Welcome */}
        <Grid size={{ xs: 12, md: 8, lg: 9 }}>
          <Paper 
            elevation={2} 
            sx={{ 
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden'
            }}
          >
            {selectedSession ? (
              <ChatWindow 
                session={selectedSession}
                onBackToSessions={handleBackToSessions}
              />
            ) : showNewSession ? (
              <Box 
                sx={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'center',
                  height: '100%',
                  flexDirection: 'column',
                  gap: 2
                }}
              >
                <ChatIcon sx={{ fontSize: 64, color: 'text.secondary' }} />
                <Typography variant="h5" color="text.secondary">
                  Create a new chat session
                </Typography>
                <Typography variant="body1" color="text.secondary" textAlign="center">
                  Start a new conversation about quantitative finance research
                </Typography>
              </Box>
            ) : (
              <Box 
                sx={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  justifyContent: 'center',
                  height: '100%',
                  flexDirection: 'column',
                  gap: 2
                }}
              >
                <ChatIcon sx={{ fontSize: 64, color: 'text.secondary' }} />
                <Typography variant="h5" color="text.secondary">
                  Welcome to RAG Chat
                </Typography>
                <Typography variant="body1" color="text.secondary" textAlign="center">
                  Select a chat session or create a new one to start exploring<br />
                  quantitative finance research papers
                </Typography>
              </Box>
            )}
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default ChatPage;

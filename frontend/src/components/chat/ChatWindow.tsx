import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  IconButton,
  List,
  ListItem,
  ListItemText,
  Avatar,
  Divider,
  Chip,
  CircularProgress,
  Alert,
  useTheme,
  useMediaQuery
} from '@mui/material';
import {
  Send as SendIcon,
  ArrowBack as ArrowBackIcon,
  Refresh as RefreshIcon,
  ContentCopy as CopyIcon,
  ThumbUp as ThumbUpIcon,
  ThumbDown as ThumbDownIcon
} from '@mui/icons-material';
import { ChatSession, ChatMessage } from '../../types/chat';
import { useChatMessages } from '../../hooks/useQueries/useChat';
import { useSendChatMessage, useSubmitMessageFeedback } from '../../hooks/useMutations/useChatMutations';

interface ChatWindowProps {
  session: ChatSession;
  onBackToSessions: () => void;
}

const ChatWindow: React.FC<ChatWindowProps> = ({ session, onBackToSessions }) => {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [message, setMessage] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const { data: messages = [], isLoading, error, refetch } = useChatMessages(session.sessionId);
  const { mutate: sendMessage, isPending } = useSendChatMessage();
  const { mutate: submitFeedback } = useSubmitMessageFeedback();

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Focus input when component mounts
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSendMessage = async () => {
    if (!message.trim() || isPending) return;

    const trimmedMessage = message.trim();
    setMessage('');
    setIsTyping(true);

    try {
      await sendMessage({
        sessionId: session.sessionId,
        data: {
          message: trimmedMessage,
          modelName: session.modelName,
          temperature: session.temperature,
          maxTokens: session.maxTokens
        }
      });
      
      // Refetch messages to get the new ones
      await refetch();
    } catch (error) {
      console.error('Failed to send message:', error);
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const handleCopyMessage = (content: string) => {
    navigator.clipboard.writeText(content);
  };

  const handleFeedback = async (messageId: string, rating: number, isHelpful?: boolean) => {
    try {
      await submitFeedback({
        sessionId: session.sessionId,
        messageId: messageId,
        data: {
          rating,
          isHelpful: isHelpful
        }
      });
    } catch (error) {
      console.error('Failed to submit feedback:', error);
    }
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString([], { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  if (isLoading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 2 }}>
        <Alert severity="error">
          Error loading messages: {error.message}
        </Alert>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Box
        sx={{
          p: 2,
          borderBottom: 1,
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          gap: 2
        }}
      >
        <IconButton onClick={onBackToSessions} size="small">
          <ArrowBackIcon />
        </IconButton>
        <Box sx={{ flexGrow: 1 }}>
          <Typography variant="h6" noWrap>
            {session.title}
          </Typography>
                     <Typography variant="body2" color="text.secondary">
             {session.messageCount} messages • {session.modelName}
           </Typography>
        </Box>
        <IconButton onClick={() => refetch()} size="small">
          <RefreshIcon />
        </IconButton>
      </Box>

      {/* Messages */}
      <Box sx={{ flexGrow: 1, overflow: 'auto', p: 2 }}>
        <List sx={{ p: 0 }}>
          {messages.map((msg, index) => (
                         <React.Fragment key={msg.id}>
              <ListItem
                sx={{
                  flexDirection: 'column',
                  alignItems: 'flex-start',
                  p: 0,
                  mb: 2
                }}
              >
                {/* Message Header */}
                <Box
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 1,
                    mb: 1,
                    width: '100%'
                  }}
                >
                  <Avatar
                    sx={{
                      width: 32,
                      height: 32,
                      bgcolor: msg.role === 'user' ? 'primary.main' : 'secondary.main'
                    }}
                  >
                    {msg.role === 'user' ? 'U' : 'A'}
                  </Avatar>
                  <Typography variant="body2" color="text.secondary">
                    {msg.role === 'user' ? 'You' : 'Assistant'}
                  </Typography>
                                     <Typography variant="caption" color="text.secondary" sx={{ ml: 'auto' }}>
                     {formatTimestamp(msg.timestamp)}
                   </Typography>
                </Box>

                {/* Message Content */}
                <Box
                  sx={{
                    ml: 4,
                    width: 'calc(100% - 48px)',
                    wordBreak: 'break-word'
                  }}
                >
                  <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                    {msg.content}
                  </Typography>

                                     {/* Context Papers */}
                   {msg.contextPapers && msg.contextPapers.length > 0 && (
                     <Box sx={{ mt: 1 }}>
                       <Typography variant="caption" color="text.secondary">
                         Sources:
                       </Typography>
                                                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}>
                           {msg.contextPapers.map((paperId: string, idx: number) => (
                           <Chip
                             key={idx}
                             label={paperId}
                             size="small"
                             variant="outlined"
                             sx={{ fontSize: '0.7rem' }}
                           />
                         ))}
                       </Box>
                     </Box>
                   )}

                  {/* Message Actions */}
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 1,
                      mt: 1
                    }}
                  >
                    <IconButton
                      size="small"
                      onClick={() => handleCopyMessage(msg.content)}
                      title="Copy message"
                    >
                      <CopyIcon fontSize="small" />
                    </IconButton>
                    
                    {msg.role === 'assistant' && (
                      <>
                                                 <IconButton
                           size="small"
                           onClick={() => handleFeedback(msg.id, 5, true)}
                           title="Helpful"
                           color={msg.isHelpful === true ? 'primary' : 'default'}
                         >
                           <ThumbUpIcon fontSize="small" />
                         </IconButton>
                         <IconButton
                           size="small"
                           onClick={() => handleFeedback(msg.id, 1, false)}
                           title="Not helpful"
                           color={msg.isHelpful === false ? 'error' : 'default'}
                         >
                           <ThumbDownIcon fontSize="small" />
                         </IconButton>
                      </>
                    )}
                  </Box>
                </Box>
              </ListItem>
              
              {index < messages.length - 1 && <Divider sx={{ my: 1 }} />}
            </React.Fragment>
          ))}
          
          {/* Typing Indicator */}
          {isTyping && (
            <ListItem sx={{ flexDirection: 'column', alignItems: 'flex-start', p: 0, mb: 2 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                <Avatar sx={{ width: 32, height: 32, bgcolor: 'secondary.main' }}>
                  A
                </Avatar>
                <Typography variant="body2" color="text.secondary">
                  Assistant
                </Typography>
              </Box>
              <Box sx={{ ml: 4 }}>
                <CircularProgress size={16} />
                <Typography variant="body2" color="text.secondary" sx={{ ml: 1 }}>
                  Thinking...
                </Typography>
              </Box>
            </ListItem>
          )}
        </List>
        <div ref={messagesEndRef} />
      </Box>

      {/* Input Area */}
      <Box
        sx={{
          p: 2,
          borderTop: 1,
          borderColor: 'divider',
          bgcolor: 'background.paper'
        }}
      >
        <Box sx={{ display: 'flex', gap: 1 }}>
          <TextField
            ref={inputRef}
            fullWidth
            multiline
            maxRows={4}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your message here... (Press Enter to send, Shift+Enter for new line)"
            variant="outlined"
            size="small"
            disabled={isPending}
          />
          <IconButton
            onClick={handleSendMessage}
            disabled={!message.trim() || isPending}
            color="primary"
            sx={{ alignSelf: 'flex-end' }}
          >
            {isPending ? <CircularProgress size={24} /> : <SendIcon />}
          </IconButton>
        </Box>
        
        {/* Session Info */}
                 <Box sx={{ mt: 1, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
           <Typography variant="caption" color="text.secondary">
             Model: {session.modelName} • Temp: {session.temperature} • Max Tokens: {session.maxTokens}
           </Typography>
           <Typography variant="caption" color="text.secondary">
             {session.totalTokens} tokens used
           </Typography>
         </Box>
      </Box>
    </Box>
  );
};

export default ChatWindow;

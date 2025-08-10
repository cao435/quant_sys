import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Slider,
  FormControlLabel,
  Switch,
  Grid,
  Alert,
  useTheme
} from '@mui/material';
import { Add as AddIcon } from '@mui/icons-material';
import { ChatSessionCreate } from '../../types/chat';
import { useCreateChatSession } from '../../hooks/useMutations/useChatMutations';

interface NewSessionProps {
  onSessionCreated: (session: any) => void;
  onCancel: () => void;
}

const NewSession: React.FC<NewSessionProps> = ({ onSessionCreated, onCancel }) => {
  const theme = useTheme();
  const [formData, setFormData] = useState<ChatSessionCreate>({
    title: '',
    description: '',
    modelName: 'gpt-3.5-turbo',
    temperature: 0.7,
    maxTokens: 1000,
    systemPrompt: 'You are a helpful AI assistant specialized in quantitative finance and research papers.'
  });

  const { mutate: createSession, isPending, error } = useCreateChatSession();

  const handleInputChange = (field: keyof ChatSessionCreate, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      const newSession = await createSession(formData);
      onSessionCreated(newSession);
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  const modelOptions = [
    { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo' },
    { value: 'gpt-4', label: 'GPT-4' },
    { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
    { value: 'claude-3-sonnet', label: 'Claude 3 Sonnet' },
    { value: 'claude-3-opus', label: 'Claude 3 Opus' }
  ];

  return (
    <Paper elevation={3} sx={{ p: 3, maxWidth: 600, mx: 'auto' }}>
      <Typography variant="h5" component="h2" gutterBottom>
        <AddIcon sx={{ mr: 1, verticalAlign: 'middle' }} />
        创建新会话
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          创建会话失败: {error.message}
        </Alert>
      )}

      <Box component="form" onSubmit={handleSubmit}>
        <Grid container spacing={3}>
          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              label="会话标题"
              value={formData.title || ''}
              onChange={(e) => handleInputChange('title', e.target.value)}
              required
              placeholder="例如: 量化策略讨论"
            />
          </Grid>

          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              label="描述"
              value={formData.description || ''}
              onChange={(e) => handleInputChange('description', e.target.value)}
              multiline
              rows={2}
              placeholder="会话的简要描述"
            />
          </Grid>

          <Grid size={{ xs: 12, md: 6 }}>
            <FormControl fullWidth>
              <InputLabel>AI模型</InputLabel>
              <Select
                value={formData.modelName || 'gpt-3.5-turbo'}
                label="AI模型"
                onChange={(e) => handleInputChange('modelName', e.target.value)}
              >
                {modelOptions.map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    {option.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>

          <Grid size={{ xs: 12, md: 6 }}>
            <FormControl fullWidth>
              <InputLabel>最大令牌数</InputLabel>
              <Select
                value={formData.maxTokens || 1000}
                label="最大令牌数"
                onChange={(e) => handleInputChange('maxTokens', e.target.value)}
              >
                <MenuItem value={500}>500</MenuItem>
                <MenuItem value={1000}>1000</MenuItem>
                <MenuItem value={2000}>2000</MenuItem>
                <MenuItem value={4000}>4000</MenuItem>
                <MenuItem value={8000}>8000</MenuItem>
              </Select>
            </FormControl>
          </Grid>

          <Grid size={{ xs: 12 }}>
            <Typography gutterBottom>
              创造性 (Temperature): {formData.temperature}
            </Typography>
            <Slider
              value={formData.temperature}
              onChange={(_, value) => handleInputChange('temperature', value)}
              min={0}
              max={2}
              step={0.1}
              marks={[
                { value: 0, label: '保守' },
                { value: 1, label: '平衡' },
                { value: 2, label: '创造性' }
              ]}
              valueLabelDisplay="auto"
            />
          </Grid>

          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              label="系统提示词"
              value={formData.systemPrompt || ''}
              onChange={(e) => handleInputChange('systemPrompt', e.target.value)}
              multiline
              rows={3}
              placeholder="定义AI助手的角色和行为"
            />
          </Grid>



          <Grid size={{ xs: 12 }}>
            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'flex-end' }}>
              <Button
                variant="outlined"
                onClick={onCancel}
                disabled={isPending}
              >
                取消
              </Button>
              <Button
                type="submit"
                variant="contained"
                startIcon={<AddIcon />}
                disabled={isPending || !formData.title?.trim()}
              >
                {isPending ? '创建中...' : '创建会话'}
              </Button>
            </Box>
          </Grid>
        </Grid>
      </Box>
    </Paper>
  );
};

export default NewSession;

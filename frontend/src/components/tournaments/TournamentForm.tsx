import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Container,
  Paper,
  TextField,
  Button,
  Box,
  Typography,
  Alert,
  CircularProgress,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  SelectChangeEvent,
} from '@mui/material';
import { ArrowBack as ArrowBackIcon } from '@mui/icons-material';
import { tournamentAPI } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';

const TournamentForm: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(!!id);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [formData, setFormData] = useState({
    name: '',
    game_title: '',
    description: '',
    rules: '',
    format_type: 'single_elimination',
    min_team_size: 2,
    max_team_size: 5,
    max_participants: 8,
  });

  useEffect(() => {
    if (id) {
      loadTournament();
    }
    // eslint-disable-next-line
  }, [id]);

  const loadTournament = async () => {
    try {
      setLoading(true);
      const response = await tournamentAPI.getById(Number(id));
      const tournament = response.data.tournament || response.data;
      
      // Check if user is organizer
      if (user?.id !== tournament.organizer?.id && user?.role !== 'admin') {
        setError('You do not have permission to edit this tournament');
        return;
      }

      setFormData({
        name: tournament.name,
        game_title: tournament.game_title,
        description: tournament.description || '',
        rules: tournament.rules || '',
        format_type: tournament.format_type,
        min_team_size: tournament.min_team_size || 2,
        max_team_size: tournament.max_team_size || 5,
        max_participants: tournament.max_participants || 8,
      });
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load tournament');
    } finally {
      setLoading(false);
    }
  };

  // Handler for TextField changes
  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: ['min_team_size', 'max_team_size', 'max_participants'].includes(name)
        ? parseInt(value) || 0
        : value,
    }));
  };

  // Handler for Select changes
  const handleSelectChange = (event: SelectChangeEvent<string>) => {
    const { name, value } = event.target;
    setFormData(prev => ({
      ...prev,
      [name as string]: value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    // Validation
    if (!formData.name.trim()) {
      setError('Tournament name is required');
      return;
    }

    if (!formData.game_title.trim()) {
      setError('Game title is required');
      return;
    }

    if (formData.min_team_size <= 0 || formData.max_team_size <= 0) {
      setError('Team sizes must be greater than 0');
      return;
    }

    if (formData.min_team_size > formData.max_team_size) {
      setError('Minimum team size cannot be greater than maximum');
      return;
    }

    if (formData.max_participants < 2) {
      setError('Tournament must have at least 2 participants');
      return;
    }

    try {
      setSubmitting(true);
      setError('');

      if (id) {
        // Update existing tournament
        await tournamentAPI.update(Number(id), formData);
      } else {
        // Create new tournament
        await tournamentAPI.create(formData);
      }

      navigate('/tournaments');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to save tournament');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <Container sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '80vh' }}>
        <CircularProgress />
      </Container>
    );
  }

  return (
    <Container maxWidth="md" sx={{ mt: 4, mb: 4 }}>
      <Button startIcon={<ArrowBackIcon />} onClick={() => navigate(-1)} sx={{ mb: 2 }}>
        Back
      </Button>

      <Paper sx={{ p: 4 }}>
        <Typography variant="h4" gutterBottom>
          {id ? 'Edit Tournament' : 'Create Tournament'}
        </Typography>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
            {error}
          </Alert>
        )}

        <form onSubmit={handleSubmit}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {/* Tournament Name */}
            <TextField
              label="Tournament Name"
              name="name"
              value={formData.name}
              onChange={handleTextChange}
              fullWidth
              required
              placeholder="e.g., Spring Championship 2024"
            />

            {/* Game Title */}
            <TextField
              label="Game Title"
              name="game_title"
              value={formData.game_title}
              onChange={handleTextChange}
              fullWidth
              required
              placeholder="e.g., League of Legends, Valorant"
            />

            {/* Format */}
            <FormControl fullWidth>
              <InputLabel>Tournament Format</InputLabel>
              <Select
                name="format_type"
                value={formData.format_type}
                onChange={handleSelectChange}
                label="Tournament Format"
              >
                <MenuItem value="single_elimination">Single Elimination</MenuItem>
                <MenuItem value="double_elimination">Double Elimination</MenuItem>
                <MenuItem value="round_robin">Round Robin</MenuItem>
              </Select>
            </FormControl>

            {/* Team Size */}
            <Box sx={{ display: 'flex', gap: 2 }}>
              <TextField
                label="Min Team Size"
                name="min_team_size"
                type="number"
                value={formData.min_team_size}
                onChange={handleTextChange}
                inputProps={{ min: 1 }}
                sx={{ flex: 1 }}
                required
              />
              <TextField
                label="Max Team Size"
                name="max_team_size"
                type="number"
                value={formData.max_team_size}
                onChange={handleTextChange}
                inputProps={{ min: 1 }}
                sx={{ flex: 1 }}
                required
              />
            </Box>

            {/* Max Participants */}
            <TextField
              label="Max Participants"
              name="max_participants"
              type="number"
              value={formData.max_participants}
              onChange={handleTextChange}
              inputProps={{ min: 2 }}
              required
              helperText="Must be a power of 2 for elimination brackets (e.g., 4, 8, 16)"
            />

            {/* Description */}
            <TextField
              label="Description"
              name="description"
              value={formData.description}
              onChange={handleTextChange}
              fullWidth
              multiline
              rows={4}
              placeholder="Tournament description..."
            />

            {/* Rules */}
            <TextField
              label="Rules"
              name="rules"
              value={formData.rules}
              onChange={handleTextChange}
              fullWidth
              multiline
              rows={4}
              placeholder="Tournament rules..."
            />

            {/* Submit Buttons */}
            <Box sx={{ display: 'flex', gap: 2 }}>
              <Button
                variant="contained"
                type="submit"
                disabled={submitting}
                sx={{ flex: 1 }}
              >
                {submitting ? (
                  <CircularProgress size={24} color="inherit" />
                ) : id ? (
                  'Update Tournament'
                ) : (
                  'Create Tournament'
                )}
              </Button>
              <Button
                variant="outlined"
                onClick={() => navigate(-1)}
                disabled={submitting}
              >
                Cancel
              </Button>
            </Box>
          </Box>
        </form>
      </Paper>
    </Container>
  );
};

export default TournamentForm;
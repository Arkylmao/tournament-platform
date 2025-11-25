import React, { useState, useEffect } from 'react';
import {
  Container, Paper, TextField, Button, Typography,
  Box, Alert, MenuItem, AppBar, Toolbar, IconButton
} from '@mui/material';
import { ArrowBack } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { teamAPI, tournamentAPI } from '../../services/api';
import { Tournament } from '../../types/tournament';

const TeamForm: React.FC = () => {
  const [name, setName] = useState('');
  const [tag, setTag] = useState('');
  const [tournamentId, setTournamentId] = useState<number | ''>('');
  const [tournaments, setTournaments] = useState<Tournament[]>([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    loadTournaments();
  }, []);

  const loadTournaments = async () => {
    try {
      const response = await tournamentAPI.getAll({ status: 'registration_open' });
      setTournaments(response.data.tournaments || []);
    } catch (err) {
      console.error('Error loading tournaments:', err);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !tag.trim() || !tournamentId) {
      setError('Please fill in all fields');
      return;
    }

    setLoading(true);
    setError('');

    try {
      await teamAPI.create({
        name: name.trim(),
        tag: tag.trim().toUpperCase(),
        tournament_id: Number(tournamentId),
      });

      // Redirect to teams list after successful creation
      navigate('/teams');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to create team');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <AppBar position="static">
        <Toolbar>
          <IconButton edge="start" color="inherit" onClick={() => navigate('/teams')}>
            <ArrowBack />
          </IconButton>
          <Typography variant="h6">Create Team</Typography>
        </Toolbar>
      </AppBar>

      <Container maxWidth="sm" sx={{ mt: 4 }}>
        <Paper elevation={3} sx={{ p: 4 }}>
          <Typography variant="h5" gutterBottom align="center">
            Create New Team
          </Typography>

          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          <Box component="form" onSubmit={handleSubmit}>
            <TextField
              fullWidth
              label="Team Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              margin="normal"
              required
            />

            <TextField
              fullWidth
              label="Team Tag (Abbreviation)"
              value={tag}
              onChange={(e) => setTag(e.target.value.toUpperCase())}
              margin="normal"
              required
              inputProps={{ maxLength: 10 }}
              helperText="3-10 characters"
            />

            <TextField
              fullWidth
              select
              label="Tournament"
              value={tournamentId}
              onChange={(e) => setTournamentId(Number(e.target.value))}
              margin="normal"
              required
            >
              {tournaments.length === 0 ? (
                <MenuItem disabled>No tournaments available</MenuItem>
              ) : (
                tournaments.map((tournament) => (
                  <MenuItem key={tournament.id} value={tournament.id}>
                    {tournament.name} - {tournament.game_title}
                  </MenuItem>
                ))
              )}
            </TextField>

            <Button
              type="submit"
              fullWidth
              variant="contained"
              sx={{ mt: 3 }}
              disabled={loading || tournaments.length === 0}
            >
              {loading ? 'Creating...' : 'Create Team'}
            </Button>

            <Button
              fullWidth
              variant="outlined"
              sx={{ mt: 2 }}
              onClick={() => navigate('/teams')}
            >
              Cancel
            </Button>
          </Box>
        </Paper>
      </Container>
    </Box>
  );
};

export default TeamForm;
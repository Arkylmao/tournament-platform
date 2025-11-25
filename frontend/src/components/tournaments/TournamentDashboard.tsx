import React, { useState, useEffect } from 'react';
import {
  Container, Typography, Card, CardContent, CardActions,
  Button, Box, AppBar, Toolbar, IconButton, Chip, Alert,
  Dialog, DialogTitle, DialogContent, Grid as Grid
} from '@mui/material';
import { Add as AddIcon, Logout as LogoutIcon } from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import { Tournament } from '../../types/tournament';
import { tournamentAPI } from '../../services/api';
import { useNavigate } from 'react-router-dom';
import CreateTournamentForm from './CreateTournamentForm';

const TournamentDashboard: React.FC = () => {
  const [tournaments, setTournaments] = useState<Tournament[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    loadTournaments();
  }, []);

  const loadTournaments = async () => {
    try {
      setLoading(true);
      const response = await tournamentAPI.getAll();
      console.log('API Response:', response.data); // Debug line
      // Axios wraps response in data, so it's response.data.tournaments
      setTournaments(response.data.tournaments || []);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load tournaments');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'upcoming': return 'info';
      case 'registration_open': return 'success';
      case 'registration_closed': return 'warning';
      case 'in_progress': return 'primary';
      case 'completed': return 'default';
      default: return 'default';
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <>
      <AppBar position="static">
        <Toolbar>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Tournament System
          </Typography>
          <Button color="inherit" onClick={() => navigate('/teams')}>
            My Teams
          </Button>
          <Typography variant="body1" sx={{ mx: 2 }}>
            {user?.full_name} ({user?.role})
          </Typography>
          <IconButton color="inherit" onClick={handleLogout}>
            <LogoutIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Typography variant="h4">Tournaments</Typography>
          {(user?.role === 'organizer' || user?.role === 'admin') && (
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={() => setCreateDialogOpen(true)}
            >
              Create Tournament
            </Button>
          )}
        </Box>

        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

        {loading ? (
          <Typography>Loading tournaments...</Typography>
        ) : tournaments.length === 0 ? (
          <Alert severity="info">No tournaments available</Alert>
        ) : (
          <Grid container spacing={3}>
            {tournaments.map((tournament) => (
              <Grid size={{ xs: 12, sm: 6, md: 4 }} key={tournament.id}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      {tournament.name}
                      {tournament.organizer?.id === user?.id && (
                        <Chip 
                          label="Your Tournament" 
                          color="success" 
                          size="small" 
                          sx={{ ml: 1 }} 
                        />
                      )}
                    </Typography>
                    <Typography color="text.secondary" gutterBottom>
                      {tournament.game_title}
                    </Typography>
                    <Chip
                      label={tournament.status.replace('_', ' ').toUpperCase()}
                      color={getStatusColor(tournament.status)}
                      size="small"
                      sx={{ mb: 1 }}
                    />
                    <Typography variant="body2" sx={{ mt: 1 }}>
                      {tournament.current_participants} / {tournament.max_participants} participants
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Format: {tournament.format_type}
                    </Typography>
                    <Typography variant="caption" display="block" sx={{ mt: 1 }}>
                      Organizer: {tournament.organizer?.full_name}
                    </Typography>
                  </CardContent>
                  <CardActions>
                    <Button
                      size="small"
                      onClick={() => navigate(`/tournaments/${tournament.id}`)}
                    >
                      View Details
                    </Button>
                  </CardActions>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Container>

      <Dialog
        open={createDialogOpen}
        onClose={() => setCreateDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Create New Tournament</DialogTitle>
        <DialogContent>
          <CreateTournamentForm
            onSuccess={() => {
              setCreateDialogOpen(false);
              loadTournaments();
            }}
            onCancel={() => setCreateDialogOpen(false)}
          />
        </DialogContent>
      </Dialog>
    </>
  );
};

export default TournamentDashboard;

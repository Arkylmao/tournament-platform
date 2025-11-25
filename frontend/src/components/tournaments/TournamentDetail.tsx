import React, { useState, useEffect } from 'react';
import {
  Container, Typography, Paper, Box, Button, Chip, Alert,
  CircularProgress, Divider, Card, CardContent, IconButton
} from '@mui/material';
import Grid from '@mui/material/Grid';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowBack as ArrowBackIcon,
  HowToReg as RegisterIcon,
  Cancel as UnregisterIcon,
  Edit as EditIcon,
} from '@mui/icons-material';
import { Tournament } from '../../types/tournament';
import { tournamentAPI } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import { useTeam } from '../../contexts/TeamContext';
import dayjs from 'dayjs';
import TournamentRegistration from './TournamentRegistration';
import RegisteredTeamsList from './RegisteredTeamsList';
import TournamentBracket from './bracket/TournamentBracket';

const TournamentDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [tournament, setTournament] = useState<Tournament | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  const [registrationOpen, setRegistrationOpen] = useState(false);
  
  const { user } = useAuth();
  const { teams } = useTeam();
  const navigate = useNavigate();

  useEffect(() => {
    loadTournament();
    // eslint-disable-next-line
  }, [id]);

  const loadTournament = async () => {
    try {
      setLoading(true);
      const response = await tournamentAPI.getById(Number(id));
      setTournament(response.data.tournament || response.data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load tournament');
    } finally {
      setLoading(false);
    }
  };

  const handleUnregister = async () => {
    if (!tournament) return;

    if (!window.confirm('Are you sure you want to unregister from this tournament?')) return;

    try {
      setActionLoading(true);
      await tournamentAPI.unregister(tournament.id);
      await loadTournament();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to unregister');
    } finally {
      setActionLoading(false);
    }
  };

  const handleStartRegistration = async () => {
    if (!tournament) return;
    
    try {
      setActionLoading(true);
      await tournamentAPI.startRegistration(tournament.id);
      await loadTournament();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to start registration');
    } finally {
      setActionLoading(false);
    }
  };

  const handleCloseRegistration = async () => {
    if (!tournament) return;
    
    try {
      setActionLoading(true);
      await tournamentAPI.closeRegistration(tournament.id);
      await loadTournament();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to close registration');
    } finally {
      setActionLoading(false);
    }
  };

  const handleGenerateBracket = async () => {
    if (!tournament) return;
    
    try {
      setActionLoading(true);
      await tournamentAPI.generateBracket(tournament.id);
      await loadTournament();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to generate bracket');
    } finally {
      setActionLoading(false);
    }
  };

  // Check if user is organizer or admin
  const isOrganizer = user?.id === tournament?.organizer?.id || user?.role === 'admin';

  // Check if user is captain of at least one team
  const captainTeams = teams.filter(team => team.captain?.id === user?.id);
  const canRegister = () => {
    if (!tournament || !user) return false;
    if (tournament.status !== 'registration_open') return false;
    if (tournament.is_registered) return false;
    return captainTeams.length > 0;
  };

  if (loading) {
    return (
      <Container sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '80vh' }}>
        <CircularProgress />
      </Container>
    );
  }

  if (!tournament) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="error">Tournament not found</Alert>
      </Container>
    );
  }

  const registeredTeamsCount = tournament.registered_teams_count || 0;
  const maxParticipants = tournament.max_participants || '∞';

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Button
        startIcon={<ArrowBackIcon />}
        onClick={() => navigate('/tournaments')}
        sx={{ mb: 2 }}
      >
        Back to Tournaments
      </Button>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      <Paper sx={{ p: 4 }}>
        {/* Tournament Header */}
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', mb: 3 }}>
          <Box>
            <Typography variant="h3" gutterBottom>
              {tournament.name}
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
              <Chip
                label={tournament.status.replace('_', ' ').toUpperCase()}
                color={
                  tournament.status === 'registration_open'
                    ? 'success'
                    : tournament.status === 'ongoing'
                    ? 'warning'
                    : 'default'
                }
              />
              <Chip label={tournament.game_title} color="primary" />
              <Chip label={tournament.format_type.replace('_', ' ')} />
              {tournament.is_registered && <Chip label="✓ Registered" color="success" />}
            </Box>
          </Box>

          {/* Action Buttons */}
          <Box sx={{ display: 'flex', gap: 1, flexDirection: 'column' }}>
            {/* Player Registration */}
            {canRegister() && (
              <Button
                variant="contained"
                startIcon={<RegisterIcon />}
                onClick={() => setRegistrationOpen(true)}
                disabled={actionLoading}
              >
                Register Team
              </Button>
            )}

            {/* Player Unregister */}
            {tournament.is_registered && tournament.status === 'registration_open' && (
              <Button
                variant="outlined"
                color="error"
                startIcon={<UnregisterIcon />}
                onClick={handleUnregister}
                disabled={actionLoading}
              >
                Unregister
              </Button>
            )}

            {/* Organizer Controls */}
            {isOrganizer && (
              <>
                {tournament.status === 'upcoming' && (
                  <Button
                    variant="contained"
                    onClick={handleStartRegistration}
                    disabled={actionLoading}
                  >
                    Start Registration
                  </Button>
                )}

                {tournament.status === 'registration_open' && (
                  <Button
                    variant="outlined"
                    onClick={handleCloseRegistration}
                    disabled={actionLoading}
                  >
                    Close Registration
                  </Button>
                )}

                {tournament.status === 'registration_closed' && (
                  <Button
                    variant="contained"
                    color="secondary"
                    onClick={handleGenerateBracket}
                    disabled={actionLoading}
                  >
                    Generate Bracket
                  </Button>
                )}

                <Button
                  variant="outlined"
                  startIcon={<EditIcon />}
                  onClick={() => navigate(`/tournaments/${tournament.id}/edit`)}
                  disabled={actionLoading}
                >
                  Edit Tournament
                </Button>
              </>
            )}
          </Box>
        </Box>

        {/* Registration Status Card */}
        {tournament.status === 'registration_open' && (
          <Card variant="outlined" sx={{ mb: 3, bgcolor: 'info.light' }}>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Registration Status
              </Typography>
              <Typography variant="body1" color="text.secondary" paragraph>
                <strong>{registeredTeamsCount} / {maxParticipants}</strong> teams registered
              </Typography>
              {typeof maxParticipants === 'number' && registeredTeamsCount < maxParticipants && (
                <Typography variant="body2" color="text.secondary">
                  Captains can register their teams now. Go to "My Teams" to register your team!
                </Typography>
              )}
              {typeof maxParticipants === 'number' && registeredTeamsCount >= maxParticipants && (
                <Alert severity="warning" sx={{ mt: 1 }}>
                  Tournament is full! Registration is closed.
                </Alert>
              )}
            </CardContent>
          </Card>
        )}

        <Divider sx={{ my: 3 }} />

        {/* Tournament Information Grids */}
        <Grid container spacing={3}>
          {/* Tournament Details */}
          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Tournament Details
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Game:</strong> {tournament.game_title}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Format:</strong> {tournament.format_type.replace('_', ' ')}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Teams:</strong> {registeredTeamsCount} / {maxParticipants}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Organizer:</strong> {tournament.organizer?.full_name || 'Unknown'}
                </Typography>
                {tournament.min_team_size && (
                  <Typography variant="body2" color="text.secondary" paragraph>
                    <strong>Min Team Size:</strong> {tournament.min_team_size}
                  </Typography>
                )}
                {tournament.max_team_size && (
                  <Typography variant="body2" color="text.secondary">
                    <strong>Max Team Size:</strong> {tournament.max_team_size}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Schedule */}
          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Schedule
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Registration Start:</strong>
                  <br />
                  {dayjs(tournament.registration_start).format('MMM D, YYYY h:mm A')}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Registration End:</strong>
                  <br />
                  {dayjs(tournament.registration_end).format('MMM D, YYYY h:mm A')}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Tournament Start:</strong>
                  <br />
                  {dayjs(tournament.tournament_start).format('MMM D, YYYY h:mm A')}
                </Typography>
                {tournament.tournament_end && (
                  <Typography variant="body2" color="text.secondary">
                    <strong>Tournament End:</strong>
                    <br />
                    {dayjs(tournament.tournament_end).format('MMM D, YYYY h:mm A')}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Registered Teams */}
          {tournament.status !== 'upcoming' && registeredTeamsCount > 0 && (
            <Grid size = {{xs : 12}}>
              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Registered Teams ({registeredTeamsCount})
                  </Typography>
                  <RegisteredTeamsList tournamentId={tournament.id} />
                </CardContent>
              </Card>
            </Grid>
          )}

          {/* Empty State for Registered Teams */}
          {tournament.status !== 'upcoming' && registeredTeamsCount === 0 && (
            <Grid size = {{xs : 12}}>
              <Card variant="outlined">
                <CardContent>
                  <Alert severity="info">
                    No teams have registered for this tournament yet.
                  </Alert>
                </CardContent>
              </Card>
            </Grid>
          )}

          {/* Description */}
          {tournament.description && (
            <Grid size = {{xs : 12}}>
              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Description
                  </Typography>
                  <Typography variant="body1">
                    {tournament.description}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          )}

          {/* Bracket Section */}
          {tournament.status !== 'registration_open' && tournament.status !== 'upcoming' && (
            <Grid size = {{xs : 12}}>
              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Tournament Bracket
                  </Typography>
                  <TournamentBracket tournamentId={tournament.id} />
                </CardContent>
              </Card>
            </Grid>
          )}

          {/* Rules */}
          {tournament.rules && (
            <Grid size = {{xs : 12}}>
              <Card variant="outlined">
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    Rules
                  </Typography>
                  <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                    {tournament.rules}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          )}
        </Grid>
      </Paper>

      {/* Registration Dialog */}
      {tournament && (
        <TournamentRegistration
          open={registrationOpen}
          onClose={() => setRegistrationOpen(false)}
          tournament={tournament}
          onSuccess={loadTournament}
        />
      )}
    </Container>
  );
};

export default TournamentDetail;
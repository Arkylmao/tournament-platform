import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Container,
  Card,
  CardContent,
  Typography,
  Box,
  Button,
  CircularProgress,
  Alert,
  Chip,
  Divider,
  List,
  ListItem,
  ListItemText,
} from '@mui/material';
import Grid from '@mui/material/Grid';
import { ArrowBack as ArrowBackIcon, Edit as EditIcon } from '@mui/icons-material';
import { matchAPI } from '../../services/api';
import { useAuth } from '../../contexts/AuthContext';
import MatchCard from './MatchCard';
import MatchResultForm from './MatchResultForm';
import dayjs from 'dayjs';

const MatchDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [match, setMatch] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [resultFormOpen, setResultFormOpen] = useState(false);

  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    loadMatch();
    // Poll every 10 seconds for updates
    const interval = setInterval(loadMatch, 10000);
    return () => clearInterval(interval);
    // eslint-disable-next-line
  }, [id]);

  const loadMatch = async () => {
    try {
      setLoading(true);
      const response = await matchAPI.getById(Number(id));
      setMatch(response.data.match || response.data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load match');
    } finally {
      setLoading(false);
    }
  };

  // Check if user is captain of either team
  const isCaptain = () => {
    if (!user || !match) return false;
    return (
      user.id === match.team_a?.captain?.id ||
      user.id === match.team_b?.captain?.id
    );
  };

  const canSubmitResult = () => {
    return isCaptain() && (match?.status === 'pending' || match?.status === 'ongoing');
  };

  if (loading && !match) {
    return (
      <Container sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Container>
    );
  }

  if (error) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="error">{error}</Alert>
      </Container>
    );
  }

  if (!match) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="error">Match not found</Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Button
        startIcon={<ArrowBackIcon />}
        onClick={() => navigate(-1)}
        sx={{ mb: 2 }}
      >
        Back
      </Button>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      {/* Match Card Display */}
      <MatchCard match={match} showDetails={false} />

      <Box sx={{ mt: 3 }}>
        <Grid container spacing={3}>
          {/* Team A Details */}
          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {match.team_a?.name || 'TBD'}
                </Typography>
                {match.team_a?.tag && (
                  <Chip label={match.team_a.tag} size="small" sx={{ mb: 2 }} />
                )}

                <Typography variant="subtitle2" gutterBottom>
                  Captain: {match.team_a?.captain?.full_name || 'Unknown'}
                </Typography>

                {match.team_a?.members && match.team_a.members.length > 0 && (
                  <>
                    <Divider sx={{ my: 2 }} />
                    <Typography variant="subtitle2" gutterBottom>
                      Roster ({match.team_a.members.length})
                    </Typography>
                    <List dense>
                      {match.team_a.members.map((member: any) => (
                        <ListItem key={member.id}>
                          <ListItemText primary={member.full_name} />
                        </ListItem>
                      ))}
                    </List>
                  </>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Team B Details */}
          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {match.team_b?.name || 'TBD'}
                </Typography>
                {match.team_b?.tag && (
                  <Chip label={match.team_b.tag} size="small" sx={{ mb: 2 }} />
                )}

                <Typography variant="subtitle2" gutterBottom>
                  Captain: {match.team_b?.captain?.full_name || 'Unknown'}
                </Typography>

                {match.team_b?.members && match.team_b.members.length > 0 && (
                  <>
                    <Divider sx={{ my: 2 }} />
                    <Typography variant="subtitle2" gutterBottom>
                      Roster ({match.team_b.members.length})
                    </Typography>
                    <List dense>
                      {match.team_b.members.map((member: any) => (
                        <ListItem key={member.id}>
                          <ListItemText primary={member.full_name} />
                        </ListItem>
                      ))}
                    </List>
                  </>
                )}
              </CardContent>
            </Card>
          </Grid>

          {/* Match Information */}
          <Grid size = {{xs : 12}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Match Information
                </Typography>

                {match.scheduled_time && (
                  <Typography variant="body2" color="text.secondary" paragraph>
                    <strong>Scheduled:</strong>{' '}
                    {dayjs(match.scheduled_time).format('MMM D, YYYY h:mm A')}
                  </Typography>
                )}

                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Round:</strong> {match.round || 'N/A'}
                </Typography>

                <Typography variant="body2" color="text.secondary">
                  <strong>Status:</strong> {match.status}
                </Typography>

                {canSubmitResult() && (
                  <Button
                    variant="contained"
                    startIcon={<EditIcon />}
                    onClick={() => setResultFormOpen(true)}
                    sx={{ mt: 2 }}
                    fullWidth
                  >
                    Submit Result
                  </Button>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </Box>

      {/* Result Form Dialog */}
      {match && (
        <MatchResultForm
          open={resultFormOpen}
          onClose={() => setResultFormOpen(false)}
          match={match}
          onSuccess={loadMatch}
        />
      )}
    </Container>
  );
};

export default MatchDetail;
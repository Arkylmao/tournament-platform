import React, { useState, useEffect } from 'react';
import {
  Container,
  Typography,
  Paper,
  Box,
  Button,
  Alert,
  CircularProgress,
  List,
  ListItem,
  ListItemText,
  Chip,
  Divider,
  Card,
  CardContent,
  IconButton,
} from '@mui/material';
import Grid from '@mui/material/Grid';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowBack, Edit, Delete, ExitToApp } from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import { teamAPI } from '../../services/api';
import { Team } from '../../types/tournament';

const TeamDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [team, setTeam] = useState<Team | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    loadTeam();
    // eslint-disable-next-line
  }, [id]);

  const loadTeam = async () => {
    try {
      setLoading(true);
      const response = await teamAPI.getById(Number(id));
      setTeam(response.data.team || response.data);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load team');
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveMember = async (memberId: number) => {
    if (!team) return;
    
    if (!window.confirm('Are you sure you want to remove this member?')) return;
    
    try {
      setActionLoading(true);
      await teamAPI.removeMember(team.id, memberId);
      // Refresh team data
      await loadTeam();
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to remove member');
    } finally {
      setActionLoading(false);
    }
  };

  const handleLeaveTeam = async () => {
    if (!team) return;
    
    if (!window.confirm('Are you sure you want to leave this team?')) return;
    
    try {
      setActionLoading(true);
      await teamAPI.leave(team.id);
      navigate('/teams');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to leave team');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeleteTeam = async () => {
    if (!team) return;
    
    if (!window.confirm('Are you sure you want to delete this team? This action cannot be undone.')) return;
    
    try {
      setActionLoading(true);
      await teamAPI.delete(team.id);
      navigate('/teams');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to delete team');
    } finally {
      setActionLoading(false);
    }
  };

  const isTeamCaptain = () => {
    return team?.captain?.id === user?.id;
  };

  const isTeamMember = () => {
    return team?.members?.some(member => member.id === user?.id);
  };

  if (loading) {
    return (
      <Container sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
        <CircularProgress />
      </Container>
    );
  }

  if (!team) {
    return (
      <Container sx={{ mt: 4 }}>
        <Alert severity="error">Team not found</Alert>
      </Container>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
      <Button 
        startIcon={<ArrowBack />} 
        onClick={() => navigate('/teams')} 
        sx={{ mb: 2 }}
      >
        Back to Teams
      </Button>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Paper sx={{ p: 4 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'start', mb: 3 }}>
          <Box>
            <Typography variant="h3" gutterBottom>
              {team.name}
            </Typography>
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              <Chip label={`Tag: ${team.tag}`} color="primary" />
              {isTeamCaptain() && <Chip label="You are Captain" color="success" />}
              {isTeamMember() && !isTeamCaptain() && <Chip label="Member" color="info" />}
            </Box>
          </Box>
          
          {isTeamCaptain() && (
            <Box sx={{ display: 'flex', gap: 1, flexDirection: 'column' }}>
              <Button
                variant="outlined"
                startIcon={<Edit />}
                onClick={() => navigate(`/teams/${team.id}/edit`)}
                disabled={actionLoading}
              >
                Edit Team
              </Button>
              <Button
                variant="outlined"
                color="error"
                startIcon={<Delete />}
                onClick={handleDeleteTeam}
                disabled={actionLoading}
              >
                Delete Team
              </Button>
            </Box>
          )}
          
          {isTeamMember() && !isTeamCaptain() && (
            <Button
              variant="outlined"
              color="warning"
              startIcon={<ExitToApp />}
              onClick={handleLeaveTeam}
              disabled={actionLoading}
            >
              Leave Team
            </Button>
          )}
        </Box>

        <Divider sx={{ my: 3 }} />

        <Grid container spacing={3}>
          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>Team Information</Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Team Name:</strong> {team.name}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Tag:</strong> {team.tag}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Captain:</strong> {team.captain?.full_name || 'Unknown'}
                </Typography>
                <Typography variant="body2" color="text.secondary" paragraph>
                  <strong>Members:</strong> {team.members?.length || 0}
                </Typography>
                {team.seed !== null && team.seed !== undefined && (
                  <Typography variant="body2" color="text.secondary">
                    <strong>Seed:</strong> #{team.seed}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>

          <Grid size = {{xs : 12, md : 6}}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  Team Roster ({team.members?.length || 0})
                </Typography>
                {team.members && team.members.length > 0 ? (
                  <List>
                    {team.members.map((member, index) => (
                      <React.Fragment key={member.id}>
                        <ListItem>
                          <ListItemText primary={member.full_name} />
                          {member.id === team.captain.id && (
                            <Chip label="Captain" size="small" color="primary" sx={{ mr: 1 }} />
                          )}
                          {user?.id === team.captain.id && member.id !== team.captain.id && (
                            <IconButton
                              edge="end"
                              color="error"
                              onClick={() => handleRemoveMember(member.id)}
                              disabled={actionLoading}
                            >
                              <Delete />
                            </IconButton>
                          )}
                        </ListItem>
                        {index < team.members.length - 1 && <Divider />}
                      </React.Fragment>
                    ))}
                  </List>
                ) : (
                  <Alert severity="info">No members in this team yet.</Alert>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </Paper>
    </Container>
  );
};

export default TeamDetail;
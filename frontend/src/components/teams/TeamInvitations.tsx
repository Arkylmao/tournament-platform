import React, { useState, useEffect } from 'react';
import {
  Container, Typography, Card, CardContent, CardActions,
  Button, Box, AppBar, Toolbar, IconButton, Alert, CircularProgress, Chip
} from '@mui/material';
import Grid from '@mui/material/Grid';
import { ArrowBack } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { teamAPI } from '../../services/api';
import { TeamInvitation } from '../../types/tournament';

const TeamInvitations: React.FC = () => {
  const [invitations, setInvitations] = useState<TeamInvitation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchInvitations();
  }, []);

  const fetchInvitations = async () => {
    try {
      setLoading(true);
      const response = await teamAPI.getInvitations();
      setInvitations(response.data.invitations || []);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load invitations');
    } finally {
      setLoading(false);
    }
  };

  const handleAccept = async (invitationId: number) => {
    try {
      await teamAPI.acceptInvitation(invitationId);
      setInvitations(invitations.filter(inv => inv.id !== invitationId));
      alert('Invitation accepted! You are now part of the team.');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to accept invitation');
    }
  };

  const handleDecline = async (invitationId: number) => {
    try {
      await teamAPI.declineInvitation(invitationId);
      setInvitations(invitations.filter(inv => inv.id !== invitationId));
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to decline invitation');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="80vh">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <AppBar position="static">
        <Toolbar>
          <IconButton edge="start" color="inherit" onClick={() => navigate('/teams')}>
            <ArrowBack />
          </IconButton>
          <Typography variant="h6">Team Invitations</Typography>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
            {error}
          </Alert>
        )}

        <Typography variant="h4" gutterBottom>
          Pending Invitations
        </Typography>

        {invitations.length === 0 ? (
          <Card>
            <CardContent>
              <Typography variant="body1" color="text.secondary" align="center">
                No pending invitations
              </Typography>
            </CardContent>
          </Card>
        ) : (
          <Grid container spacing={3}>
            {invitations.map((invitation) => (
              <Grid size={{ xs: 12, md: 6 }} key={invitation.id}>
                <Card>
                  <CardContent>
                    <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                      <Typography variant="h6">
                        {invitation.team.name}
                      </Typography>
                      <Chip label={invitation.team.tag} size="small" />
                    </Box>
                    
                    <Typography variant="body2" color="text.secondary" gutterBottom>
                      Invited by: {invitation.invited_by.full_name}
                    </Typography>
                    
                    {invitation.message && (
                      <Typography variant="body2" sx={{ mt: 2, fontStyle: 'italic' }}>
                        "{invitation.message}"
                      </Typography>
                    )}
                    
                    <Typography variant="caption" color="text.secondary" display="block" mt={2}>
                      {new Date(invitation.created_at).toLocaleDateString()}
                    </Typography>
                  </CardContent>
                  <CardActions>
                    <Button
                      variant="contained"
                      color="primary"
                      onClick={() => handleAccept(invitation.id)}
                    >
                      Accept
                    </Button>
                    <Button
                      variant="outlined"
                      color="error"
                      onClick={() => handleDecline(invitation.id)}
                    >
                      Decline
                    </Button>
                  </CardActions>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Container>
    </Box>
  );
};

export default TeamInvitations;
import React, { useState } from 'react';
import {
  Container, Typography, Card, CardContent, CardActions,
  Button, Box, AppBar, Toolbar, IconButton, Alert,
  CircularProgress, Chip, Stack, Dialog, DialogTitle,
  DialogContent, DialogActions, TextField
} from '@mui/material';
import Grid from '@mui/material/Grid';
import {
  Add as AddIcon,
  Logout as LogoutIcon,
  Dashboard as DashboardIcon,
  Notifications as NotificationsIcon
} from '@mui/icons-material';
import { useAuth } from '../../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { useTeam } from '../../contexts/TeamContext';
import { teamAPI } from '../../services/api';

const TeamList: React.FC = () => {
  const {
    teams,
    invitations,
    loading,
    error,
    fetchTeams,
    acceptInvitation,
    declineInvitation,
  } = useTeam();

  const { user, logout } = useAuth();
  const navigate = useNavigate();

  // Local state for modals
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false);
  const [teamToDelete, setTeamToDelete] = useState<number | null>(null);
  const [inviteDialogOpen, setInviteDialogOpen] = useState(false);
  const [selectedTeamId, setSelectedTeamId] = useState<number | null>(null);
  const [inviteUsername, setInviteUsername] = useState('');
  const [inviteMessage, setInviteMessage] = useState('');
  const [localError, setLocalError] = useState('');

  // Handlers to bring up dialogs for invite/delete
  const handleOpenInvite = (teamId: number) => {
    setSelectedTeamId(teamId);
    setInviteDialogOpen(true);
  };
  const handleCloseInvite = () => {
    setInviteDialogOpen(false);
    setInviteUsername('');
    setInviteMessage('');
  };

  const handleOpenDelete = (teamId: number) => {
    setTeamToDelete(teamId);
    setDeleteDialogOpen(true);
  };
  const handleCloseDelete = () => {
    setDeleteDialogOpen(false);
    setTeamToDelete(null);
  };

  // Delete team handler (delegates to useTeam fetch after real API call)
  const handleDeleteTeam = async () => {
    if (!teamToDelete) return;
    try {
      // Perform delete via your original teamAPI if delete support is not in context
      await fetch(`/api/teams/${teamToDelete}`, { method: 'DELETE', credentials: 'include' });
      fetchTeams();
      handleCloseDelete();
    } catch (err: any) {
      setLocalError(err.response?.data?.error || 'Failed to delete team');
    }
  };

  // Invite handler (delegates to your existing teamAPI)
  const handleInviteMember = async () => {
    if (!selectedTeamId || !inviteUsername.trim()) return;
    try {
        // Use teamAPI instead of fetch with wrong URL
        await teamAPI.invite(selectedTeamId, inviteUsername, inviteMessage);
        handleCloseInvite();
        alert('Invitation sent successfully!');
    } catch (err: any) {
        setLocalError(err.response?.data?.error || 'Failed to send invitation');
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
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            My Teams
          </Typography>
          {invitations.length > 0 && (
            <Chip
              label={`${invitations.length} Invite${invitations.length > 1 ? 's' : ''}`}
              color="primary"
              sx={{ mr: 2 }}
              onClick={() => navigate('/teams/invitations')}
            />
          )}
          <IconButton color="inherit" onClick={() => navigate('/tournaments')}>
            <DashboardIcon />
          </IconButton>
          <IconButton color="inherit" onClick={() => navigate('/notifications')}>
            <NotificationsIcon />
          </IconButton>
          <IconButton color="inherit" onClick={logout}>
            <LogoutIcon />
          </IconButton>
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        {(error || localError) && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setLocalError('')}>
            {error || localError}
          </Alert>
        )}

        <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
          <Typography variant="h4">My Teams ({teams.length})</Typography>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => navigate('/teams/create')}
          >
            Create Team
          </Button>
        </Box>

        {teams.length === 0 ? (
          <Card>
            <CardContent>
              <Typography variant="body1" color="text.secondary" align="center">
                You are not part of any teams yet. Create one to get started!
              </Typography>
            </CardContent>
          </Card>
        ) : (
          <Grid container spacing={3}>
            {teams.map((team) => (
            <Grid size={{ xs: 12, md: 6, lg: 4 }} key={team.id}>
                <Card>
                  <CardContent>
                    <Typography variant="h6" gutterBottom>
                      {team.name}
                    </Typography>
                    <Chip label={team.tag} size="small" sx={{ mb: 1 }} />
                    <Stack spacing={1} mt={2}>
                      <Typography variant="body2" color="text.secondary">
                        Captain: {team.captain.full_name}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Members: {team.member_count}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Record: {team.wins || 0}W - {team.losses || 0}L
                      </Typography>
                    </Stack>
                  </CardContent>
                  <CardActions>
                    <Button size="small" onClick={() => navigate(`/teams/${team.id}`)}>
                      View Details
                    </Button>
                    {user?.id === team.captain.id && (
                      <>
                        <Button
                          size="small"
                          onClick={() => handleOpenInvite(team.id)}
                        >
                          Invite
                        </Button>
                        <Button
                          size="small"
                          color="error"
                          onClick={() => handleOpenDelete(team.id)}
                        >
                          Delete
                        </Button>
                      </>
                    )}
                  </CardActions>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Container>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialogOpen} onClose={handleCloseDelete}>
        <DialogTitle>Delete Team</DialogTitle>
        <DialogContent>
          Are you sure you want to delete this team? This action cannot be undone.
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseDelete}>Cancel</Button>
          <Button onClick={handleDeleteTeam} color="error" variant="contained">
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* Invite Member Dialog */}
      <Dialog open={inviteDialogOpen} onClose={handleCloseInvite}>
        <DialogTitle>Invite Team Member</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Username"
            fullWidth
            value={inviteUsername}
            onChange={(e) => setInviteUsername(e.target.value)}
          />
          <TextField
            margin="dense"
            label="Message (optional)"
            fullWidth
            multiline
            rows={3}
            value={inviteMessage}
            onChange={(e) => setInviteMessage(e.target.value)}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={handleCloseInvite}>Cancel</Button>
          <Button onClick={handleInviteMember} variant="contained">
            Send Invitation
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default TeamList;
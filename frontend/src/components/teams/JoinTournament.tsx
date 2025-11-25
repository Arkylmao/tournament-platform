import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Alert,
  MenuItem,
  TextField,
  Typography,
  CircularProgress,
} from '@mui/material';
import { Add as AddIcon } from '@mui/icons-material';
import { teamAPI } from '../../services/api';
import { Team } from '../../types/tournament';

interface JoinTournamentProps {
  tournamentId: number;
  onSuccess?: () => void;
}

const JoinTournament: React.FC<JoinTournamentProps> = ({ tournamentId, onSuccess }) => {
  const [open, setOpen] = useState(false);
  const [teams, setTeams] = useState<Team[]>([]);
  const [selectedTeamId, setSelectedTeamId] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingTeams, setLoadingTeams] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (open) {
      loadUserTeams();
    }
  }, [open]);

  const loadUserTeams = async () => {
    try {
      setLoadingTeams(true);
      const response = await teamAPI.getAll({ tournament_id: tournamentId });
      // Filter teams where user is captain (only captains can register teams)
      const userTeams = response.data.teams || response.data || [];
      setTeams(userTeams);
      
      if (userTeams.length === 0) {
        setError('You need to create a team first before registering for a tournament.');
      }
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load your teams');
    } finally {
      setLoadingTeams(false);
    }
  };

  const handleOpen = () => {
    setOpen(true);
    setError('');
    setSelectedTeamId('');
  };

  const handleClose = () => {
    setOpen(false);
    setError('');
    setSelectedTeamId('');
  };

  const handleSubmit = async () => {
    if (!selectedTeamId) {
      setError('Please select a team');
      return;
    }

    try {
      setLoading(true);
      setError('');
      await teamAPI.registerForTournament(parseInt(selectedTeamId), tournamentId);
      handleClose();
      if (onSuccess) onSuccess();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to register team for tournament');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <Button
        variant="contained"
        startIcon={<AddIcon />}
        onClick={handleOpen}
        color="success"
      >
        Register Team
      </Button>

      <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
        <DialogTitle>Register Team for Tournament</DialogTitle>
        <DialogContent>
          {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

          {loadingTeams ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
              <CircularProgress />
            </Box>
          ) : teams.length === 0 ? (
            <Alert severity="info" sx={{ mt: 2 }}>
              <Typography variant="body2">
                You don't have any teams yet. Create a team first to register for this tournament.
              </Typography>
            </Alert>
          ) : (
            <>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Select which team you want to register for this tournament:
              </Typography>
              <TextField
                select
                fullWidth
                label="Select Team"
                value={selectedTeamId}
                onChange={(e) => setSelectedTeamId(e.target.value)}
                margin="normal"
              >
                {teams.map((team) => (
                  <MenuItem key={team.id} value={team.id}>
                    {team.name} [{team.tag}] - {team.members?.length || 0} members
                  </MenuItem>
                ))}
              </TextField>
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={handleClose} disabled={loading}>
            Cancel
          </Button>
          <Button
            onClick={handleSubmit}
            variant="contained"
            disabled={loading || teams.length === 0 || !selectedTeamId}
          >
            {loading ? 'Registering...' : 'Register Team'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default JoinTournament;
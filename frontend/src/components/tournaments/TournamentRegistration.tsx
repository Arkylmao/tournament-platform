import React, { useState, useEffect } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  Typography,
  Box,
  Chip,
  CircularProgress,
  List,
  ListItem,
  ListItemText,
} from '@mui/material';
import { Tournament, Team } from '../../types/tournament';
import { useTeam } from '../../contexts/TeamContext';
import { useAuth } from '../../contexts/AuthContext';

interface TournamentRegistrationProps {
  open: boolean;
  onClose: () => void;
  tournament: Tournament;
  onSuccess: () => void;
}

const TournamentRegistration: React.FC<TournamentRegistrationProps> = ({
  open,
  onClose,
  tournament,
  onSuccess,
}) => {
  const { teams } = useTeam();
  const { user } = useAuth();
  const [selectedTeamId, setSelectedTeamId] = useState<number | ''>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Filter teams where user is captain (by comparing user.id with team.captain.id)
  const captainTeams = teams.filter(team => team.captain?.id === user?.id);
  const selectedTeam = captainTeams.find(t => t.id === selectedTeamId);

  // Reset on open
  useEffect(() => {
    if (open) {
      setSelectedTeamId('');
      setError('');
    }
  }, [open]);

  // Validation checks
  const canRegister = () => {
    if (!selectedTeam) return { valid: false, message: 'Please select a team' };

    const memberCount = selectedTeam.member_count || selectedTeam.members?.length || 0;

    // Check minimum team size
    if (tournament.min_team_size && memberCount < tournament.min_team_size) {
      return {
        valid: false,
        message: `Team needs at least ${tournament.min_team_size} members (currently has ${memberCount})`,
      };
    }

    // Check maximum team size
    if (tournament.max_team_size && memberCount > tournament.max_team_size) {
      return {
        valid: false,
        message: `Team cannot exceed ${tournament.max_team_size} members (currently has ${memberCount})`,
      };
    }

    // Check if tournament is full
    const registeredCount = tournament.registered_teams_count || 0;
    if (tournament.max_participants && registeredCount >= tournament.max_participants) {
      return {
        valid: false,
        message: 'Tournament is full',
      };
    }

    // Check if already registered
    if (tournament.is_registered) {
      return {
        valid: false,
        message: 'You have already registered a team for this tournament',
      };
    }

    return { valid: true, message: '' };
  };

  const validation = canRegister();

  const handleRegister = async () => {
    if (!selectedTeamId) return;

    setLoading(true);
    setError('');

    try {
      const response = await fetch(
        `http://localhost:5001/api/tournaments/${tournament.id}/register`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${localStorage.getItem('token')}`,
          },
          body: JSON.stringify({ team_id: selectedTeamId }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Registration failed');
      }

      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to register team');
    } finally {
      setLoading(false);
    }
  };

  const registeredTeamsCount = tournament.registered_teams_count || 0;
  const maxParticipants = tournament.max_participants || '∞';

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Register Team for Tournament</DialogTitle>
      <DialogContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {captainTeams.length === 0 ? (
          <Alert severity="warning">
            You need to be a team captain to register for tournaments. Create a team first!
          </Alert>
        ) : (
          <>
            <Typography variant="body2" color="text.secondary" gutterBottom>
              Select a team to register for <strong>{tournament.name}</strong>
            </Typography>

            {/* Tournament Requirements */}
            <Box sx={{ my: 2, p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
              <Typography variant="subtitle2" gutterBottom>
                Tournament Requirements:
              </Typography>
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                {tournament.min_team_size && (
                  <Chip
                    label={`Min: ${tournament.min_team_size} players`}
                    size="small"
                    color="info"
                  />
                )}
                {tournament.max_team_size && (
                  <Chip
                    label={`Max: ${tournament.max_team_size} players`}
                    size="small"
                    color="info"
                  />
                )}
                <Chip
                  label={`${registeredTeamsCount}/${maxParticipants} teams registered`}
                  size="small"
                  color="primary"
                />
              </Box>
            </Box>

            {/* Team Selection */}
            <FormControl fullWidth sx={{ mt: 2 }}>
              <InputLabel>Select Your Team</InputLabel>
              <Select
                value={selectedTeamId}
                onChange={(e) => setSelectedTeamId(e.target.value as number)}
                label="Select Your Team"
              >
                {captainTeams.map((team) => {
                  const memberCount = team.member_count || team.members?.length || 0;
                  const isEligible =
                    (!tournament.min_team_size || memberCount >= tournament.min_team_size) &&
                    (!tournament.max_team_size || memberCount <= tournament.max_team_size);

                  return (
                    <MenuItem key={team.id} value={team.id} disabled={!isEligible}>
                      <Box sx={{ display: 'flex', justifyContent: 'space-between', width: '100%' }}>
                        <span>
                          {team.name} ({team.tag})
                        </span>
                        <Chip
                          label={`${memberCount} members`}
                          size="small"
                          color={isEligible ? 'success' : 'error'}
                          sx={{ ml: 1 }}
                        />
                      </Box>
                    </MenuItem>
                  );
                })}
              </Select>
            </FormControl>

            {/* Selected Team Details */}
            {selectedTeam && (
              <Box sx={{ mt: 2, p: 2, bgcolor: 'background.paper', borderRadius: 1 }}>
                <Typography variant="subtitle2" gutterBottom>
                  Team Details:
                </Typography>
                <List dense>
                  <ListItem>
                    <ListItemText
                      primary="Team Name"
                      secondary={`${selectedTeam.name} (${selectedTeam.tag})`}
                    />
                  </ListItem>
                  <ListItem>
                    <ListItemText
                      primary="Members"
                      secondary={`${selectedTeam.member_count || selectedTeam.members?.length || 0} players`}
                    />
                  </ListItem>
                </List>
              </Box>
            )}

            {/* Validation Message */}
            {selectedTeamId && !validation.valid && (
              <Alert severity="error" sx={{ mt: 2 }}>
                {validation.message}
              </Alert>
            )}
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>
          Cancel
        </Button>
        <Button
          onClick={handleRegister}
          variant="contained"
          disabled={loading || !validation.valid || captainTeams.length === 0}
        >
          {loading ? <CircularProgress size={24} /> : 'Register Team'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default TournamentRegistration;
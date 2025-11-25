import React, { useState, useEffect } from 'react';
import {
  List,
  ListItem,
  ListItemText,
  Divider,
  CircularProgress,
  Alert,
  Box,
  Chip,
  Typography,
  Avatar,
} from '@mui/material';
import { Team } from '../../types/tournament';
import { tournamentAPI } from '../../services/api';

interface RegisteredTeamsListProps {
  tournamentId: number;
}

const RegisteredTeamsList: React.FC<RegisteredTeamsListProps> = ({ tournamentId }) => {
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    loadParticipants();
    // Poll every 10 seconds to show live updates
    const interval = setInterval(loadParticipants, 10000);
    return () => clearInterval(interval);
    // eslint-disable-next-line
  }, [tournamentId]);

  const loadParticipants = async () => {
    try {
      const response = await tournamentAPI.getParticipants(tournamentId);
      setTeams(response.data.participants || []);
      setError('');
    } catch (err: any) {
      console.error('Error loading participants:', err);
      setError(err.response?.data?.error || 'Failed to load teams');
    } finally {
      setLoading(false);
    }
  };

  if (loading && teams.length === 0) {
    return (
      <Box display="flex" justifyContent="center" p={2}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return <Alert severity="error">{error}</Alert>;
  }

  if (teams.length === 0) {
    return <Alert severity="info">No teams have registered yet</Alert>;
  }

  return (
    <List sx={{ width: '100%' }}>
      {teams.map((team, index) => {
        const memberCount = team.member_count || team.members?.length || 0;
        const captainName = team.captain?.full_name || 'Unknown';

        return (
          <React.Fragment key={team.id}>
            <ListItem
              sx={{
                flexDirection: 'column',
                alignItems: 'flex-start',
                py: 2,
                '&:hover': {
                  backgroundColor: 'action.hover',
                },
              }}
            >
              {/* Team Header */}
              <Box
                sx={{
                  width: '100%',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  mb: 1,
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  {/* Rank Number */}
                  <Avatar
                    sx={{
                      width: 32,
                      height: 32,
                      bgcolor: 'primary.main',
                      fontSize: '0.875rem',
                    }}
                  >
                    {index + 1}
                  </Avatar>

                  {/* Team Info */}
                  <Box>
                    <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
                      {team.name}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Tag: <strong>{team.tag}</strong>
                    </Typography>
                  </Box>
                </Box>

                {/* Team Status Chips */}
                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                  <Chip
                    label={`${memberCount} Members`}
                    size="small"
                    color="primary"
                    variant="outlined"
                  />
                  <Chip label="Registered ✓" size="small" color="success" />
                </Box>
              </Box>

              {/* Team Details */}
              <Box
                sx={{
                  width: '100%',
                  display: 'flex',
                  gap: 3,
                  pl: 6, // Indent under avatar
                  flexWrap: 'wrap',
                }}
              >
                <Box>
                  <Typography variant="caption" color="text.secondary" display="block">
                    CAPTAIN
                  </Typography>
                  <Typography variant="body2">{captainName}</Typography>
                </Box>

                <Box>
                  <Typography variant="caption" color="text.secondary" display="block">
                    MEMBERS
                  </Typography>
                  <Typography variant="body2">{memberCount} players</Typography>
                </Box>

                {team.seed && (
                  <Box>
                    <Typography variant="caption" color="text.secondary" display="block">
                      SEED
                    </Typography>
                    <Typography variant="body2">#{team.seed}</Typography>
                  </Box>
                )}

                {team.wins !== undefined && team.losses !== undefined && (
                  <Box>
                    <Typography variant="caption" color="text.secondary" display="block">
                      RECORD
                    </Typography>
                    <Typography variant="body2">
                      {team.wins}W - {team.losses}L
                    </Typography>
                  </Box>
                )}
              </Box>

              {/* Team Members List (Optional - show first 3) */}
              {team.members && team.members.length > 0 && (
                <Box sx={{ width: '100%', pl: 6, mt: 1 }}>
                  <Typography variant="caption" color="text.secondary" display="block" mb={0.5}>
                    ROSTER ({team.members.length})
                  </Typography>
                  <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                    {team.members.slice(0, 3).map((member) => (
                      <Chip
                        key={member.id}
                        label={member.full_name}
                        size="small"
                        variant="outlined"
                      />
                    ))}
                    {team.members.length > 3 && (
                      <Chip
                        label={`+${team.members.length - 3} more`}
                        size="small"
                        variant="outlined"
                      />
                    )}
                  </Box>
                </Box>
              )}
            </ListItem>

            {index < teams.length - 1 && <Divider />}
          </React.Fragment>
        );
      })}
    </List>
  );
};

export default RegisteredTeamsList;
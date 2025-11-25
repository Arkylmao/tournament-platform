import React from 'react';
import { Card, CardContent, Typography, Box, Chip, Button } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';

interface Team {
  id: number;
  name: string;
  tag?: string;
}

interface MatchCardProps {
  match: {
    id: number;
    team_a: Team | null;
    team_b: Team | null;
    score_a: number | null;
    score_b: number | null;
    winner_id: number | null;
    status: string;
    scheduled_time?: string;
    round?: number;
  };
  showDetails?: boolean;
}

const MatchCard: React.FC<MatchCardProps> = ({ match, showDetails = true }) => {
  const navigate = useNavigate();
  
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'ongoing': return 'warning';
      case 'pending': return 'info';
      default: return 'default';
    }
  };

  return (
    <Card
      variant="outlined"
      sx={{
        '&:hover': showDetails ? { boxShadow: 2, cursor: 'pointer' } : {},
        transition: 'all 0.3s ease',
      }}
      onClick={showDetails ? () => navigate(`/matches/${match.id}`) : undefined}
    >
      <CardContent>
        {/* Match Header */}
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
          <Typography variant="caption" color="text.secondary">
            {match.round ? `Round ${match.round}` : 'Match'} #{match.id}
          </Typography>
          <Chip
            label={match.status.toUpperCase()}
            size="small"
            color={getStatusColor(match.status)}
          />
        </Box>

        {/* Teams Display */}
        <Box display="flex" justifyContent="space-between" alignItems="center">
          {/* Team A */}
          <Box flex={1}>
            <Typography
              variant="h6"
              fontWeight={match.winner_id === match.team_a?.id ? 700 : 400}
              color={match.winner_id === match.team_a?.id ? 'success.main' : undefined}
            >
              {match.team_a?.name || 'TBD'}
            </Typography>
            {match.team_a?.tag && (
              <Typography variant="caption" color="text.secondary">
                {match.team_a.tag}
              </Typography>
            )}
          </Box>

          {/* Score */}
          <Box sx={{ mx: 3, textAlign: 'center' }}>
            {match.status === 'completed' ? (
              <Typography variant="h4" fontWeight={600}>
                {match.score_a ?? '-'} : {match.score_b ?? '-'}
              </Typography>
            ) : (
              <Typography variant="body1" color="text.secondary">
                VS
              </Typography>
            )}
          </Box>

          {/* Team B */}
          <Box flex={1} textAlign="right">
            <Typography
              variant="h6"
              fontWeight={match.winner_id === match.team_b?.id ? 700 : 400}
              color={match.winner_id === match.team_b?.id ? 'success.main' : undefined}
            >
              {match.team_b?.name || 'TBD'}
            </Typography>
            {match.team_b?.tag && (
              <Typography variant="caption" color="text.secondary">
                {match.team_b.tag}
              </Typography>
            )}
          </Box>
        </Box>

        {/* Scheduled Time */}
        {match.scheduled_time && (
          <Typography variant="caption" color="text.secondary" display="block" mt={2}>
            Scheduled: {dayjs(match.scheduled_time).format('MMM D, YYYY h:mm A')}
          </Typography>
        )}

        {/* View Details Button */}
        {showDetails && (
          <Button size="small" sx={{ mt: 2 }} fullWidth variant="outlined">
            View Details
          </Button>
        )}
      </CardContent>
    </Card>
  );
};

export default MatchCard;
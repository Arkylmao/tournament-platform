import React from 'react';
import { Card, CardContent, Typography, Box, Chip, Button } from '@mui/material';

interface Team {
  id: number;
  name: string;
}

interface BracketMatchProps {
  match: {
    id: number;
    round: number;
    match_number: number;
    team_a: Team | null;
    team_b: Team | null;
    score_a: number | null;
    score_b: number | null;
    winner_id: number | null;
    status: string;
  };
  onClick?: () => void;
}

const BracketMatch: React.FC<BracketMatchProps> = ({ match, onClick }) => {
  const { team_a, team_b, score_a, score_b, winner_id, status } = match;

  return (
    <Card
      sx={{
        mb: 2,
        background: status === 'completed' ? '#f5f5f5' : 'background.paper',
        border:
          status === 'completed'
            ? (winner_id === team_a?.id || winner_id === team_b?.id) ? '2px solid #4caf50' : ''
            : '',
        cursor: onClick ? 'pointer' : 'inherit'
      }}
      variant="outlined"
      onClick={onClick}
    >
      <CardContent sx={{ p: 2 }}>
        <Box display="flex" alignItems="center" justifyContent="space-between">
          {/* Team A */}
          <Box width="45%">
            <Typography
              fontWeight={winner_id === team_a?.id ? 700 : 400}
              color={winner_id === team_a?.id ? 'success.main' : undefined}
            >
              {team_a?.name || <i>(TBD)</i>}
            </Typography>
            <Typography fontSize={12} color="text.secondary">
              {score_a !== null && score_a !== undefined ? `Score: ${score_a}` : ''}
            </Typography>
          </Box>
          {/* Separator */}
          <Box>
            <Typography fontWeight={600} color="primary">
              VS
            </Typography>
          </Box>
          {/* Team B */}
          <Box width="45%" textAlign="right">
            <Typography
              fontWeight={winner_id === team_b?.id ? 700 : 400}
              color={winner_id === team_b?.id ? 'success.main' : undefined}
            >
              {team_b?.name || <i>(TBD)</i>}
            </Typography>
            <Typography fontSize={12} color="text.secondary">
              {score_b !== null && score_b !== undefined ? `Score: ${score_b}` : ''}
            </Typography>
          </Box>
        </Box>
        <Box mt={2} display="flex" justifyContent="space-between">
          <Chip
            size="small"
            label={status.charAt(0).toUpperCase() + status.slice(1)}
            color={status === 'completed' ? 'success' : 'info'}
          />
          {winner_id && (winner_id === team_a?.id || winner_id === team_b?.id) && (
            <Chip
              size="small"
              label={`Winner: ${winner_id === team_a?.id ? team_a?.name : team_b?.name}`}
              color="success"
            />
          )}
        </Box>
      </CardContent>
    </Card>
  );
};

export default BracketMatch;
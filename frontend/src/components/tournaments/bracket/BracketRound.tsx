import React from 'react';
import { Box, Typography } from '@mui/material';
import BracketMatch from './BracketMatch';

interface BracketRoundProps {
  roundNumber: number;
  matches: any[];
  onMatchClick?: (match: any) => void;
}

const BracketRound: React.FC<BracketRoundProps> = ({ roundNumber, matches, onMatchClick }) => (
  <Box sx={{ minWidth: 260, mx: 1 }}>
    <Typography variant="subtitle2" textAlign="center" mb={2}>
      Round {roundNumber}
    </Typography>
    {matches.map((match) => (
      <BracketMatch key={match.id} match={match} onClick={onMatchClick ? () => onMatchClick(match) : undefined} />
    ))}
  </Box>
);

export default BracketRound;
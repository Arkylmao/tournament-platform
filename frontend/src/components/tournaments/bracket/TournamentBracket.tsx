import React, { useState, useEffect } from 'react';
import { Box, CircularProgress, Alert, Typography, Divider, Dialog, DialogContent } from '@mui/material';
import { tournamentAPI } from '../../../services/api';
import BracketRound from './BracketRound';
import BracketMatch from './BracketMatch';

interface TournamentBracketProps {
  tournamentId: number;
}

const TournamentBracket: React.FC<TournamentBracketProps> = ({ tournamentId }) => {
  const [bracket, setBracket] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedMatch, setSelectedMatch] = useState<any>(null);

  useEffect(() => {
    // Load bracket when component mounts or tournamentId changes
    loadBracket();
    // Poll every 30 seconds for updates
    const interval = setInterval(loadBracket, 30000);
    return () => clearInterval(interval);
    // eslint-disable-next-line
  }, [tournamentId]);

  const loadBracket = async () => {
    try {
      setLoading(true);
      const response = await tournamentAPI.getBracket(tournamentId);
      setBracket(response.data.bracket || response.data);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load bracket');
    } finally {
      setLoading(false);
    }
  };

  if (loading && !bracket) return <CircularProgress />;
  if (error) return <Alert severity="error">{error}</Alert>;
  if (!bracket || !bracket.rounds) return <Alert severity="info">Bracket not generated yet</Alert>;

  return (
    <>
      <Box sx={{ display: 'flex', alignItems: 'stretch', overflowX: 'auto', p: 2 }}>
        {bracket.rounds.map((round: any[], idx: number) => (
          <BracketRound
            key={idx}
            roundNumber={idx + 1}
            matches={round}
            onMatchClick={setSelectedMatch}
          />
        ))}
      </Box>
      <Divider sx={{ my: 2 }} />

      {/* Optional Match Detail Dialog */}
      <Dialog open={!!selectedMatch} onClose={() => setSelectedMatch(null)} maxWidth="sm" fullWidth>
        {selectedMatch && (
          <DialogContent>
            <Typography variant="h6" gutterBottom>
              Match Details
            </Typography>
            <BracketMatch match={selectedMatch} />
          </DialogContent>
        )}
      </Dialog>
    </>
  );
};

export default TournamentBracket;
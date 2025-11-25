import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Alert,
  Box,
  Typography,
  CircularProgress,
} from '@mui/material';
import { matchAPI } from '../../services/api';

interface MatchResultFormProps {
  open: boolean;
  onClose: () => void;
  match: {
    id: number;
    team_a: { id: number; name: string };
    team_b: { id: number; name: string };
    score_a: number | null;
    score_b: number | null;
  };
  onSuccess: () => void;
}

const MatchResultForm: React.FC<MatchResultFormProps> = ({
  open,
  onClose,
  match,
  onSuccess,
}) => {
  const [scoreA, setScoreA] = useState(match.score_a?.toString() || '');
  const [scoreB, setScoreB] = useState(match.score_b?.toString() || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    const scoreANum = parseInt(scoreA);
    const scoreBNum = parseInt(scoreB);

    if (isNaN(scoreANum) || isNaN(scoreBNum)) {
      setError('Please enter valid scores');
      return;
    }

    if (scoreANum < 0 || scoreBNum < 0) {
      setError('Scores cannot be negative');
      return;
    }

    if (scoreANum === scoreBNum) {
      setError('Scores cannot be tied (for now)');
      return;
    }

    try {
      setLoading(true);
      setError('');
      await matchAPI.submitResult(match.id, scoreANum, scoreBNum);
      onSuccess();
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to submit result');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>Submit Match Result</DialogTitle>
      <DialogContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <Typography variant="body2" color="text.secondary" gutterBottom>
          Enter the final scores for this match. Both teams will need to confirm the result.
        </Typography>

        <Box sx={{ mt: 3, display: 'flex', gap: 2, alignItems: 'center' }}>
          {/* Team A Score */}
          <Box flex={1}>
            <Typography variant="subtitle2" gutterBottom>
              {match.team_a.name}
            </Typography>
            <TextField
              fullWidth
              type="number"
              label="Score"
              value={scoreA}
              onChange={(e) => setScoreA(e.target.value)}
              inputProps={{ min: 0 }}
            />
          </Box>

          {/* VS Separator */}
          <Typography variant="h6" sx={{ mt: 3 }}>
            VS
          </Typography>

          {/* Team B Score */}
          <Box flex={1}>
            <Typography variant="subtitle2" gutterBottom>
              {match.team_b.name}
            </Typography>
            <TextField
              fullWidth
              type="number"
              label="Score"
              value={scoreB}
              onChange={(e) => setScoreB(e.target.value)}
              inputProps={{ min: 0 }}
            />
          </Box>
        </Box>

        <Alert severity="info" sx={{ mt: 2 }}>
          <Typography variant="caption">
            The opposing team captain will need to confirm this result.
          </Typography>
        </Alert>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={loading}>
          Cancel
        </Button>
        <Button onClick={handleSubmit} variant="contained" disabled={loading}>
          {loading ? <CircularProgress size={24} /> : 'Submit Result'}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default MatchResultForm;
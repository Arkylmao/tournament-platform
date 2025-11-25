import React, { useState } from 'react';
import {
  Box, TextField, Button, MenuItem, Alert, Grid as Grid
} from '@mui/material';
import { LocalizationProvider, DateTimePicker } from '@mui/x-date-pickers';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import dayjs, { Dayjs } from 'dayjs';
import { tournamentAPI } from '../../services/api';
import { CreateTournamentData } from '../../types/tournament';

interface CreateTournamentFormProps {
  onSuccess: () => void;
  onCancel: () => void;
}

const numericFields = ['max_participants', 'min_participants'];

const CreateTournamentForm: React.FC<CreateTournamentFormProps> = ({ onSuccess, onCancel }) => {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    game_title: '',
    format_type: 'single_elimination',
    max_participants: 8,
    min_participants: 4,
    prize_pool: '',
    prize_currency: 'USD',
    rules: '',
    visibility: 'public'
  });

  const [registrationStart, setRegistrationStart] = useState<Dayjs | null>(dayjs());
  const [registrationEnd, setRegistrationEnd] = useState<Dayjs | null>(dayjs().add(7, 'day'));
  const [tournamentStart, setTournamentStart] = useState<Dayjs | null>(dayjs().add(8, 'day'));
  const [tournamentEnd, setTournamentEnd] = useState<Dayjs | null>(null);

  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  // Generic change handler for text / number inputs
  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: numericFields.includes(name)
        ? // parse numeric fields to number (keep fallback)
          (value === '' ? '' : parseInt(value as string, 10) || 0)
        : value,
    }));
  };

  // Separate handler for Select (MenuItem) changes if needed
  const handleSelectChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
    const data: CreateTournamentData = {
      ...formData,
      // Assert non-null with !
      registration_start: registrationStart!.toISOString(),
      registration_end: registrationEnd!.toISOString(),
      tournament_start: tournamentStart!.toISOString(),
      // Optional fields
      tournament_end: tournamentEnd ? tournamentEnd.toISOString() : undefined,
      prize_pool: formData.prize_pool ? parseFloat(formData.prize_pool) : undefined,
    };

    await tournamentAPI.create(data);
    onSuccess();
  } catch (err: any) {
    setError(err.response?.data?.error || 'Failed to create tournament');
  } finally {
    setLoading(false);
  }
};

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <Box component="form" onSubmit={handleSubmit} sx={{ mt: 2 }}>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        
        <Grid container spacing={2}>
          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              label="Tournament Name"
              name="name"
              value={formData.name}
              onChange={handleChange}
              required
            />
          </Grid>
          
          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              label="Game Title"
              name="game_title"
              value={formData.game_title}
              onChange={handleChange}
              required
            />
          </Grid>
          
          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              multiline
              rows={3}
              label="Description"
              name="description"
              value={formData.description}
              onChange={handleChange}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField
              fullWidth
              select
              label="Format"
              name="format_type"
              value={formData.format_type}
              onChange={handleSelectChange}
            >
              <MenuItem value="single_elimination">Single Elimination</MenuItem>
              <MenuItem value="double_elimination">Double Elimination</MenuItem>
              <MenuItem value="round_robin">Round Robin</MenuItem>
            </TextField>
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <TextField
              fullWidth
              select
              label="Visibility"
              name="visibility"
              value={formData.visibility}
              onChange={handleSelectChange}
            >
              <MenuItem value="public">Public</MenuItem>
              <MenuItem value="private">Private</MenuItem>
            </TextField>
          </Grid>
          
          <Grid size={{ xs: 6 }}>
            <TextField
              fullWidth
              type="number"
              label="Max Participants"
              name="max_participants"
              value={formData.max_participants}
              onChange={handleChange}
              required
            />
          </Grid>
          
          <Grid size={{ xs: 6 }}>
            <TextField
              fullWidth
              type="number"
              label="Min Participants"
              name="min_participants"
              value={formData.min_participants}
              onChange={handleChange}
              required
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 8 }}>
            <TextField
              fullWidth
              type="number"
              label="Prize Pool (optional)"
              name="prize_pool"
              value={formData.prize_pool}
              onChange={handleChange}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 4 }}>
            <TextField
              fullWidth
              label="Currency"
              name="prize_currency"
              value={formData.prize_currency}
              onChange={handleChange}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <DateTimePicker
              label="Registration Start"
              value={registrationStart}
              onChange={setRegistrationStart}
              slotProps={{ textField: { fullWidth: true } }}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <DateTimePicker
              label="Registration End"
              value={registrationEnd}
              onChange={setRegistrationEnd}
              slotProps={{ textField: { fullWidth: true } }}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <DateTimePicker
              label="Tournament Start"
              value={tournamentStart}
              onChange={setTournamentStart}
              slotProps={{ textField: { fullWidth: true } }}
            />
          </Grid>
          
          <Grid size={{ xs: 12, sm: 6 }}>
            <DateTimePicker
              label="Tournament End (optional)"
              value={tournamentEnd}
              onChange={setTournamentEnd}
              slotProps={{ textField: { fullWidth: true } }}
            />
          </Grid>
          
          <Grid size={{ xs: 12 }}>
            <TextField
              fullWidth
              multiline
              rows={4}
              label="Rules"
              name="rules"
              value={formData.rules}
              onChange={handleChange}
            />
          </Grid>
          
          <Grid size={{ xs: 12 }}>
            <Box sx={{ display: 'flex', gap: 2, justifyContent: 'flex-end' }}>
              <Button onClick={onCancel} disabled={loading}>
                Cancel
              </Button>
              <Button type="submit" variant="contained" disabled={loading}>
                {loading ? 'Creating...' : 'Create Tournament'}
              </Button>
            </Box>
          </Grid>
        </Grid>
      </Box>
    </LocalizationProvider>
  );
};

export default CreateTournamentForm;

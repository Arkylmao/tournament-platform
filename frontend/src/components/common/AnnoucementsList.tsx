import React, { useState, useEffect } from 'react';
import {
  Container, Card, CardContent, Typography, Box,
  Chip, Alert, CircularProgress, Button, Dialog,
  DialogTitle, DialogContent, DialogActions, TextField
} from '@mui/material';
import Grid from '@mui/material/Grid';
import { Add as AddIcon } from '@mui/icons-material';
import { announcementAPI } from '../../services/api';
import { Announcement } from '../../types/tournament';
import { useAuth } from '../../contexts/AuthContext';

interface AnnouncementsListProps {
  tournamentId?: number;
}

const AnnouncementsList: React.FC<AnnouncementsListProps> = ({ tournamentId }) => {
  const [announcements, setAnnouncements] = useState<Announcement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [isPinned, setIsPinned] = useState(false);

  const { user } = useAuth();
  const canCreate = user?.role === 'admin' || user?.role === 'organizer';

  useEffect(() => {
    fetchAnnouncements();
  }, [tournamentId]);

  const fetchAnnouncements = async () => {
    try {
      setLoading(true);
      const params = tournamentId ? { tournament_id: tournamentId } : {};
      const response = await announcementAPI.getAll(params);
      setAnnouncements(response.data.announcements || []);
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load announcements');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateAnnouncement = async () => {
    if (!title.trim() || !content.trim()) {
      setError('Title and content are required');
      return;
    }

    try {
      await announcementAPI.create({
        title: title.trim(),
        content: content.trim(),
        tournament_id: tournamentId,
        is_pinned: isPinned
      });

      setCreateDialogOpen(false);
      setTitle('');
      setContent('');
      setIsPinned(false);
      fetchAnnouncements();
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to create announcement');
    }
  };

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Container maxWidth="lg">
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h5">
          {tournamentId ? 'Tournament Announcements' : 'Platform Announcements'}
        </Typography>
        {canCreate && (
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setCreateDialogOpen(true)}
          >
            New Announcement
          </Button>
        )}
      </Box>

      {announcements.length === 0 ? (
        <Card>
          <CardContent>
            <Typography color="text.secondary" align="center">
              No announcements yet
            </Typography>
          </CardContent>
        </Card>
      ) : (
        <Grid container spacing={2}>
          {announcements.map((announcement) => (
            <Grid size={{ xs: 12 }} key={announcement.id}>
              <Card>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                    <Typography variant="h6">
                      {announcement.title}
                    </Typography>
                    {announcement.is_pinned && (
                      <Chip label="Pinned" color="primary" size="small" />
                    )}
                  </Box>

                  <Typography variant="body1" paragraph>
                    {announcement.content}
                  </Typography>

                  <Box display="flex" justifyContent="space-between" alignItems="center">
                    <Typography variant="caption" color="text.secondary">
                      By {announcement.author.full_name}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {new Date(announcement.created_at).toLocaleDateString()}
                    </Typography>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          ))}
        </Grid>
      )}

      {/* Create Announcement Dialog */}
      <Dialog
        open={createDialogOpen}
        onClose={() => setCreateDialogOpen(false)}
        maxWidth="md"
        fullWidth
      >
        <DialogTitle>Create Announcement</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            margin="dense"
            label="Title"
            fullWidth
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <TextField
            margin="dense"
            label="Content"
            fullWidth
            multiline
            rows={6}
            value={content}
            onChange={(e) => setContent(e.target.value)}
          />
          <Box mt={2}>
            <label>
              <input
                type="checkbox"
                checked={isPinned}
                onChange={(e) => setIsPinned(e.target.checked)}
              />
              {' '}Pin this announcement
            </label>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
          <Button onClick={handleCreateAnnouncement} variant="contained">
            Create
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default AnnouncementsList;
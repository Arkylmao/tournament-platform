import React, { useState, useEffect } from 'react';
import {
  Container, Typography, Card, CardContent, CardActions,
  Button, Box, AppBar, Toolbar, IconButton, Alert,
  CircularProgress, Chip, Stack, Dialog, DialogTitle, DialogContent
} from '@mui/material';
import Grid from '@mui/material/Grid';
import {
  ArrowBack as ArrowBackIcon,
  Delete as DeleteIcon,
  CheckCircle as CheckCircleIcon,
  Info as InfoIcon,
  ThumbUp as AcceptIcon,
  ThumbDown as DeclineIcon
} from '@mui/icons-material';
import { notificationAPI } from '../../services/api';
import { Notification } from '../../types/tournament';
import { useNavigate } from 'react-router-dom';
import { useTeam } from '../../contexts/TeamContext';

const NotificationsList: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedNotification, setSelectedNotification] = useState<Notification | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(false);

  const navigate = useNavigate();
  const { invitations, acceptInvitation, declineInvitation } = useTeam();

  useEffect(() => {
    fetchNotifications();
    // Poll for new notifications every 30 seconds
    const interval = setInterval(fetchNotifications, 30000);
    return () => clearInterval(interval);
    // eslint-disable-next-line
  }, []);

  const fetchNotifications = async () => {
    try {
      setLoading(true);
      const response = await notificationAPI.getAll({ per_page: 50 });
      setNotifications(response.data.notifications || []);
      setError('');
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to load notifications');
    } finally {
      setLoading(false);
    }
  };

  const handleMarkAsRead = async (notificationId: number) => {
    try {
      await notificationAPI.markAsRead(notificationId);
      setNotifications(notifications.map(n =>
        n.id === notificationId ? { ...n, is_read: true } : n
      ));
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to mark as read');
    }
  };

  const handleMarkAllAsRead = async () => {
    try {
      await notificationAPI.markAllAsRead();
      setNotifications(notifications.map(n => ({ ...n, is_read: true })));
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to mark all as read');
    }
  };

  const handleDelete = async (notificationId: number) => {
    try {
      await notificationAPI.delete(notificationId);
      setNotifications(notifications.filter(n => n.id !== notificationId));
    } catch (err: any) {
      setError(err.response?.data?.error || 'Failed to delete notification');
    }
  };

  const handleAcceptInvitation = async (notification: Notification) => {
    try {
      const invitation = invitations.find(
        inv => inv.team?.id === notification.team_id
      );
      if (!invitation) {
        setError('Invitation not found');
        return;
      }
      await acceptInvitation(invitation.id);
      handleDelete(notification.id);
      alert('✅ Invitation accepted!');
      navigate(`/teams/${notification.team_id}`);
    } catch (err: any) {
      setError(err.message || 'Failed to accept invitation');
    }
  };

  const handleDeclineInvitation = async (notification: Notification) => {
    try {
      const invitation = invitations.find(
        inv => inv.team?.id === notification.team_id
      );
      if (!invitation) {
        setError('Invitation not found');
        return;
      }
      await declineInvitation(invitation.id);
      handleDelete(notification.id);
      alert('❌ Invitation declined');
    } catch (err: any) {
      setError(err.message || 'Failed to decline invitation');
    }
  };

  const handleNotificationClick = (notification: Notification) => {
    if (!notification.is_read) handleMarkAsRead(notification.id);
    setSelectedNotification(notification);
    setDetailsOpen(true);
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'team_invitation':
        return <Chip label="Team Invite" size="small" color="primary" />;
      case 'tournament_update':
        return <Chip label="Tournament" size="small" color="info" />;
      case 'match_scheduled':
        return <Chip label="Match" size="small" color="warning" />;
      default:
        return <Chip label={type} size="small" />;
    }
  };

  const unreadCount = notifications.filter(n => !n.is_read).length;

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="80vh">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <AppBar position="static">
        <Toolbar>
          <IconButton edge="start" color="inherit" onClick={() => navigate('/tournaments')}>
            <ArrowBackIcon />
          </IconButton>
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            Notifications
          </Typography>
          {unreadCount > 0 && (
            <Button color="inherit" size="small" onClick={handleMarkAllAsRead}>
              Mark all read
            </Button>
          )}
        </Toolbar>
      </AppBar>

      <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
            {error}
          </Alert>
        )}

        <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
          <Typography variant="h5">
            All Notifications {unreadCount > 0 && `(${unreadCount} unread)`}
          </Typography>
        </Box>

        {notifications.length === 0 ? (
          <Card>
            <CardContent>
              <Box display="flex" alignItems="center" justifyContent="center" minHeight="300px">
                <Stack alignItems="center" spacing={2}>
                  <InfoIcon sx={{ fontSize: 48, color: 'text.secondary' }} />
                  <Typography variant="body1" color="text.secondary">
                    No notifications yet
                  </Typography>
                </Stack>
              </Box>
            </CardContent>
          </Card>
        ) : (
          <Grid container spacing={2}>
            {notifications.map((notification) => (
              <Grid size = {{xs:12 }} key={notification.id}>
                <Card
                  sx={{
                    backgroundColor: notification.is_read ? 'inherit' : 'action.hover',
                    cursor: 'pointer',
                    transition: 'all 0.3s ease',
                    '&:hover': {
                      boxShadow: 3,
                      transform: 'translateY(-2px)',
                    },
                  }}
                >
                  <CardContent
                    onClick={() => handleNotificationClick(notification)}
                  >
                    <Box display="flex" justifyContent="space-between" alignItems="start" mb={2}>
                      <Box flex={1}>
                        <Box display="flex" alignItems="center" gap={1} mb={1}>
                          {getNotificationIcon(notification.type)}
                          <Typography variant="h6" sx={{ flex: 1 }}>
                            {notification.title}
                          </Typography>
                          {!notification.is_read && (
                            <Chip label="New" size="small" color="primary" />
                          )}
                        </Box>
                      </Box>
                    </Box>
                    <Typography variant="body2" paragraph>
                      {notification.message}
                    </Typography>
                    <Stack direction="row" justifyContent="space-between" alignItems="center" mt={2}>
                      <Typography variant="caption" color="text.secondary">
                        {new Date(notification.created_at).toLocaleString()}
                      </Typography>
                    </Stack>
                  </CardContent>
                  <CardActions>
                    {notification.type === 'team_invitation' && (
                      <>
                        <Button
                          size="small"
                          color="success"
                          startIcon={<AcceptIcon />}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleAcceptInvitation(notification);
                          }}
                        >
                          Accept
                        </Button>
                        <Button
                          size="small"
                          color="error"
                          startIcon={<DeclineIcon />}
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDeclineInvitation(notification);
                          }}
                        >
                          Decline
                        </Button>
                      </>
                    )}
                    {!notification.is_read && (
                      <Button
                        size="small"
                        startIcon={<CheckCircleIcon />}
                        onClick={(e) => {
                          e.stopPropagation();
                          handleMarkAsRead(notification.id);
                        }}
                      >
                        Mark Read
                      </Button>
                    )}
                    <Button
                      size="small"
                      color="error"
                      startIcon={<DeleteIcon />}
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(notification.id);
                      }}
                    >
                      Delete
                    </Button>
                  </CardActions>
                </Card>
              </Grid>
            ))}
          </Grid>
        )}
      </Container>

      {/* Details Dialog */}
      <Dialog
        open={detailsOpen}
        onClose={() => setDetailsOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        {selectedNotification && (
          <>
            <DialogTitle>{selectedNotification.title}</DialogTitle>
            <DialogContent>
              <Box mt={2}>
                <Typography variant="body2" paragraph>
                  {selectedNotification.message}
                </Typography>
                <Stack direction="row" spacing={1} mb={2}>
                  {getNotificationIcon(selectedNotification.type)}
                </Stack>
                <Typography variant="caption" color="text.secondary">
                  {new Date(selectedNotification.created_at).toLocaleString()}
                </Typography>
                {selectedNotification.type === 'team_invitation' && (
                  <Box mt={3} display="flex" gap={1}>
                    <Button
                      fullWidth
                      color="success"
                      variant="contained"
                      startIcon={<AcceptIcon />}
                      onClick={() => {
                        handleAcceptInvitation(selectedNotification);
                        setDetailsOpen(false);
                      }}
                    >
                      Accept Invitation
                    </Button>
                    <Button
                      fullWidth
                      color="error"
                      variant="outlined"
                      startIcon={<DeclineIcon />}
                      onClick={() => {
                        handleDeclineInvitation(selectedNotification);
                        setDetailsOpen(false);
                      }}
                    >
                      Decline
                    </Button>
                  </Box>
                )}
              </Box>
            </DialogContent>
          </>
        )}
      </Dialog>
    </Box>
  );
};

export default NotificationsList;
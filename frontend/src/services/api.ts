import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5001/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle token expiration
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  register: (userData: any) => api.post('/auth/register', userData),
  login: (credentials: { username: string; password: string }) => 
    api.post('/auth/login', credentials),
  getProfile: () => api.get('/auth/profile'),
  updateProfile: (data: any) => api.put('/auth/profile', data),
  changePassword: (data: { old_password: string; new_password: string }) =>
    api.put('/auth/change-password', data),
};

// Tournament API
export const tournamentAPI = {
  getAll: (params?: any) => api.get('/tournaments', { params }),
  getById: (id: number) => api.get(`/tournaments/${id}`),
  create: (data: any) => api.post('/tournaments', data),
  update: (id: number, data: any) => api.put(`/tournaments/${id}`, data),
  delete: (id: number) => api.delete(`/tournaments/${id}`),
  startRegistration: (id: number) => api.post(`/tournaments/${id}/start-registration`),
  closeRegistration: (id: number) => api.post(`/tournaments/${id}/close-registration`),
  getLeaderboard: (id: number) => api.get(`/leaderboard/tournament/${id}`),
  register: (tournamentId: number, teamId: number) =>
    api.post(`/tournaments/${tournamentId}/register`, { team_id: teamId }),
  unregister: (tournamentId: number) =>
    api.delete(`/tournaments/${tournamentId}/register`),
  generateBracket: (id: number) =>
  api.post(`/tournaments/${id}/generate-bracket`),
  getBracket: (id: number) =>
    api.get(`/tournaments/${id}/bracket`),
  getParticipants: (id: number) =>
    api.get(`/tournaments/${id}/participants`),

};

// Team API
export const teamAPI = {
  getAll: (params?: any) => api.get('/teams', { params }),
  registerForTournament: (teamId: number, tournamentId: number) => 
    api.post(`/teams/${teamId}/tournaments/${tournamentId}/register`),
  getMyTeams: () => api.get('/teams?my_teams=true'),
  getById: (id: number) => api.get(`/teams/${id}`),
  create: (data: { name: string; tag: string; tournament_id: number }) => 
    api.post('/teams', data),
  update: (id: number, data: { name?: string; tag?: string }) => 
    api.put(`/teams/${id}`, data),
  delete: (id: number) => api.delete(`/teams/${id}`),
  invite: (teamId: number, username: string, message?: string) =>
    api.post(`/teams/${teamId}/invite`, { username, message }),
  getInvitations: () => api.get('/teams/invitations'),
  acceptInvitation: (invitationId: number) =>
    api.post(`/teams/invitations/${invitationId}/accept`),
  declineInvitation: (invitationId: number) =>
    api.post(`/teams/invitations/${invitationId}/decline`),
  leave: (teamId: number) =>
    api.post(`/teams/${teamId}/leave`),
  removeMember: (teamId: number, memberId: number) =>
    api.delete(`/teams/${teamId}/members/${memberId}`),
};

// Notification API
export const notificationAPI = {
  getAll: (params?: { unread_only?: boolean; page?: number; per_page?: number }) =>
    api.get('/notifications', { params }),
  markAsRead: (id: number) => api.post(`/notifications/${id}/read`),
  markAllAsRead: () => api.post('/notifications/read-all'),
  delete: (id: number) => api.delete(`/notifications/${id}`),
};

// Announcement API
export const announcementAPI = {
  getAll: (params?: { tournament_id?: number; page?: number; per_page?: number }) =>
    api.get('/announcements', { params }),
  getById: (id: number) => api.get(`/announcements/${id}`),
  create: (data: { title: string; content: string; tournament_id?: number; is_pinned?: boolean }) =>
    api.post('/announcements', data),
  update: (id: number, data: any) => api.put(`/announcements/${id}`, data),
  delete: (id: number) => api.delete(`/announcements/${id}`),
};

// Admin API
export const adminAPI = {
  getUsers: (params?: any) => api.get('/admin/users', { params }),
  banUser: (userId: number) => api.post(`/admin/users/${userId}/ban`),
  unbanUser: (userId: number) => api.post(`/admin/users/${userId}/unban`),
  changeUserRole: (userId: number, role: string) =>
    api.put(`/admin/users/${userId}/role`, { role }),
  getStats: () => api.get('/admin/stats'),
};

// Match API
export const matchAPI = {
  updateScore: (id: number, data: { team1_score: number; team2_score: number }) =>
    api.put(`/matches/${id}/score`, data),
  reportResult: (id: number, winnerId: number) =>
    api.post(`/matches/${id}/result`, { winner_id: winnerId }),
  getById: (matchId: number) =>
    api.get(`/matches/${matchId}`),
  confirmResult: (matchId: number) =>
    api.post(`/matches/${matchId}/confirm`),
  submitResult: (id: number, team1Score: number, team2Score: number) =>
  api.post(`/matches/${id}/result`, { 
    team1_score: team1Score, 
    team2_score: team2Score 
  }),
};

// Leaderboard API
export const leaderboardAPI = {
  getGlobal: () => api.get('/leaderboard/global'),
  getTournament: (tournamentId: number) => api.get(`/leaderboard/tournament/${tournamentId}`),
};

export default api;
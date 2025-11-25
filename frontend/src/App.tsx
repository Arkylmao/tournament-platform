import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { TeamProvider } from './contexts/TeamContext';

import LoginForm from './components/auth/LoginForm';
import RegisterForm from './components/auth/RegisterForm';
import TournamentDashboard from './components/tournaments/TournamentDashboard';
import TournamentDetail from './components/tournaments/TournamentDetail';
import TeamList from './components/teams/TeamList';
import TeamDetail from './components/teams/TeamDetail';
import TeamForm from './components/teams/TeamForm';
import TeamInvitations from './components/teams/TeamInvitations';
import NotificationList from './components/common/NotificationList';
import MatchDetail from './components/matches/MatchDetail';
import TournamentForm from './components/tournaments/TournamentForm'

const theme = createTheme({
  palette: {
    primary: {
      main: '#1976d2',
    },
    secondary: {
      main: '#dc004e',
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  
  if (loading) {
    return <div>Loading...</div>;
  }
  
  return user ? <>{children}</> : <Navigate to="/login" />;
};

const App: React.FC = () => {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <AuthProvider>
        <TeamProvider>
          <Router>
            <Routes>
              {/* Public Routes */}
              <Route path="/login" element={<LoginForm />} />
              <Route path="/register" element={<RegisterForm />} />

              {/* Tournament Routes */}
              <Route
                path="/tournaments"
                element={
                  <ProtectedRoute>
                    <TournamentDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/tournaments/:id"
                element={
                  <ProtectedRoute>
                    <TournamentDetail />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/tournaments/:id/edit"
                element={
                  <ProtectedRoute>
                    <TournamentForm />
                  </ProtectedRoute>
                }
              />

              {/* Team Routes */}
              <Route
                path="/teams"
                element={
                  <ProtectedRoute>
                    <TeamList />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/teams/create"
                element={
                  <ProtectedRoute>
                    <TeamForm />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/teams/invitations"
                element={
                  <ProtectedRoute>
                    <TeamInvitations />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/teams/:id"
                element={
                  <ProtectedRoute>
                    <TeamDetail />
                  </ProtectedRoute>
                }
              />

              {/* Match Routes */}
              <Route
                path="/matches/:id"
                element={
                  <ProtectedRoute>
                    <MatchDetail />
                  </ProtectedRoute>
                }
              />

              {/* Notification Routes */}
              <Route
                path="/notifications"
                element={
                  <ProtectedRoute>
                    <NotificationList />
                  </ProtectedRoute>
                }
              />

              {/* Default Route */}
              <Route path="/" element={<Navigate to="/tournaments" />} />
            </Routes>
          </Router>
        </TeamProvider>
      </AuthProvider>
    </ThemeProvider>
  );
};

export default App;

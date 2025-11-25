import React, { createContext, useState, useContext, useCallback, useEffect } from 'react';
import { teamAPI } from '../services/api';
import { Team, TeamInvitation } from '../types/tournament';
import { useAuth } from './AuthContext';

interface TeamContextType {
  teams: Team[];
  invitations: TeamInvitation[];
  loading: boolean;
  error: string | null;
  fetchTeams: () => Promise<void>;
  fetchInvitations: () => Promise<void>;
  acceptInvitation: (invitationId: number) => Promise<void>;
  declineInvitation: (invitationId: number) => Promise<void>;
  refreshAll: () => Promise<void>;
}

const TeamContext = createContext<TeamContextType | undefined>(undefined);

export const TeamProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [teams, setTeams] = useState<Team[]>([]);
  const [invitations, setInvitations] = useState<TeamInvitation[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { user, isAuthenticated } = useAuth(); // Get auth state

  const fetchTeams = useCallback(async () => {
    if (!isAuthenticated) return; // Don't fetch if not authenticated
    
    try {
      setLoading(true);
      const response = await teamAPI.getMyTeams();
      setTeams(response.data.teams || []);
      setError(null);
    } catch (err: any) {
      console.error('Error fetching teams:', err);
      setError(err.response?.data?.error || 'Failed to load teams');
    } finally {
      setLoading(false);
    }
  }, [isAuthenticated]);

  const fetchInvitations = useCallback(async () => {
    if (!isAuthenticated) return; // Don't fetch if not authenticated
    
    try {
      const response = await teamAPI.getInvitations();
      setInvitations(response.data.invitations || []);
      setError(null);
    } catch (err: any) {
      console.error('Error fetching invitations:', err);
      setError(err.response?.data?.error || 'Failed to load invitations');
    }
  }, [isAuthenticated]);

  const acceptInvitation = useCallback(async (invitationId: number) => {
    try {
      await teamAPI.acceptInvitation(invitationId);
      setInvitations(prev => prev.filter(inv => inv.id !== invitationId));
      await fetchTeams();
      setError(null);
    } catch (err: any) {
      const errorMsg = err.response?.data?.error || 'Failed to accept invitation';
      setError(errorMsg);
      throw new Error(errorMsg);
    }
  }, [fetchTeams]);

  const declineInvitation = useCallback(async (invitationId: number) => {
    try {
      await teamAPI.declineInvitation(invitationId);
      setInvitations(prev => prev.filter(inv => inv.id !== invitationId));
      setError(null);
    } catch (err: any) {
      const errorMsg = err.response?.data?.error || 'Failed to decline invitation';
      setError(errorMsg);
      throw new Error(errorMsg);
    }
  }, []);

  const refreshAll = useCallback(async () => {
    if (!isAuthenticated) return; // Don't fetch if not authenticated
    await Promise.all([fetchTeams(), fetchInvitations()]);
  }, [fetchTeams, fetchInvitations, isAuthenticated]);

  // Load data on mount ONLY if authenticated
  useEffect(() => {
    if (isAuthenticated) {
      refreshAll();
      
      // Poll every 30 seconds only if authenticated
      const interval = setInterval(() => {
        if (isAuthenticated) refreshAll();
      }, 30000);
      
      return () => clearInterval(interval);
    }
  }, [isAuthenticated, refreshAll]);

  const value: TeamContextType = {
    teams,
    invitations,
    loading,
    error,
    fetchTeams,
    fetchInvitations,
    acceptInvitation,
    declineInvitation,
    refreshAll,
  };

  return <TeamContext.Provider value={value}>{children}</TeamContext.Provider>;
};

export const useTeam = (): TeamContextType => {
  const context = useContext(TeamContext);
  if (!context) {
    throw new Error('useTeam must be used within TeamProvider');
  }
  return context;
};
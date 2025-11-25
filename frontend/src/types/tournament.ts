export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  role: 'admin' | 'organizer' | 'player';
  is_active: boolean;
  created_at: string;
  last_login?: string;
}

export interface Tournament {
  id: number;
  name: string;
  description: string;
  game_title: string;
  format_type: string;
  max_participants: number;
  min_participants: number;
  current_participants: number;
  status: string;
  registration_start: string;
  registration_end: string;
  tournament_start: string;
  tournament_end?: string;
  organizer: User;
  rules?: string;
  prize_pool?: number;
  prize_currency?: string;
  visibility?: string;
  is_registration_open: boolean;
  can_generate_bracket: boolean;
  has_bracket: boolean;
  bracket_data?: any;
  created_at: string;
  updated_at?: string;
  min_team_size?: number;
  max_team_size?: number;
  registered_teams_count?: number;
  is_registered?: boolean; // Whether current user's team is registered
  bracket_generated?: boolean;
}

export interface Team {
  id: number;
  name: string;
  tag: string;
  tournament_id: number;
  captain: User;
  members: User[];
  member_count: number;
  seed?: number;
  wins?: number;
  losses?: number;
  points?: number;
  created_at: string;
}

export interface TeamInvitation {
  id: number;
  team: {
    id: number;
    name: string;
    tag: string;
  };
  invited_by: {
    id: number;
    full_name: string;
  };
  invited_user_id: number;
  message: string;
  status: 'pending' | 'accepted' | 'declined';
  created_at: string;
}

export interface Notification {
  id: number;
  type: string;
  title: string;
  message: string;
  tournament_id?: number;
  team_id?: number;
  match_id?: number;
  is_read: boolean;
  created_at: string;
}

export interface Announcement {
  id: number;
  title: string;
  content: string;
  author: {
    id: number;
    username: string;
    full_name: string;
  };
  tournament_id?: number;
  is_pinned: boolean;
  created_at: string;
  updated_at: string;
}

export interface Match {
  id: number;
  tournament_id: number;
  team1?: Team;
  team2?: Team;
  winner?: Team;
  round_number: number;
  match_number: number;
  scheduled_time: string;
  status: string;
  team1_score: number;
  team2_score: number;
}

export interface CreateTournamentData {
  name: string;
  description: string;
  game_title: string;
  format_type: string;
  max_participants: number;
  min_participants: number;
  prize_pool?: number;
  prize_currency?: string;
  rules?: string;
  visibility: string;
  registration_start: string;
  registration_end: string;
  tournament_start: string;
  tournament_end?: string;
}
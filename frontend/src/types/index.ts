export type UserRole =
  | 'independent_volunteer'
  | 'ngo_volunteer'
  | 'ngo'
  | 'field_worker'
  | 'super_admin'
  | 'donor'
  | 'community_member'
  | 'college'
  | 'ngo_core_member'

export interface AuthUser {
  id: string
  email: string
  role: UserRole
  neo4j_node_id: string | null
  is_active: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  role: UserRole
  user_id: string
}

export interface Volunteer {
  id: string
  name: string
  email: string
  phone?: string
  lat: number
  lng: number
  radius_km: number
  reliability_score: number
  active_assignments: number
  hours_total: number
  tasks_completed: number
  verified: boolean
  affiliated_ngo?: string
  created_at: string
  skills: Array<{ name: string; verified: boolean }>
  badges: string[]
}

export interface Problem {
  id: string
  title: string
  description: string
  category: string
  urgency: 'low' | 'medium' | 'high' | 'critical'
  status: string
  lat: number
  lng: number
  priority_score: number
  slots_open: number
  upvote_count?: number
  skills_needed: string[]
  estimated_days?: number
  ngo_id?: string
  created_at: string
  resolved_at?: string
}

export interface NGO {
  id: string
  name: string
  registration_no: string
  region: string
  lat: number
  lng: number
  status: string
  rating: number
  fund_balance: number
  contact_email: string
  created_at: string
}

export interface Donation {
  id: string
  donor_id: string
  problem_id?: string
  ngo_id?: string
  amount: number
  status: string
  recurring: boolean
  frequency?: string
  created_at: string
}

export interface Notification {
  id: string
  type: string
  payload: Record<string, unknown>
  read: boolean
  created_at: string
}

export interface LeaderboardEntry {
  rank: number
  id: string
  name: string
  score?: number
  badge?: string
  tasks_completed?: number
  hours_total?: number
  reliability?: number
}

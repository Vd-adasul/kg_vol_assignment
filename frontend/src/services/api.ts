import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401) {
      const refreshToken = localStorage.getItem('refresh_token')
      if (refreshToken) {
        try {
          const res = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: refreshToken })
          localStorage.setItem('access_token', res.data.access_token)
          error.config.headers.Authorization = `Bearer ${res.data.access_token}`
          return api.request(error.config)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

// Auth
export const authApi = {
  register: (data: { email: string; password: string; role: string; name: string }) =>
    api.post('/auth/register', data).then((r) => r.data),
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }).then((r) => r.data),
  me: () => api.get('/auth/me').then((r) => r.data),
}

// Volunteers
export const volunteerApi = {
  register: (data: object) => api.post('/volunteers/register', data).then((r) => r.data),
  get: (id: string) => api.get(`/volunteers/${id}`).then((r) => r.data),
  update: (id: string, data: object) => api.patch(`/volunteers/${id}`, data).then((r) => r.data),
  addSkill: (id: string, skill: { name: string; proof_url?: string }) =>
    api.post(`/volunteers/${id}/skills`, skill).then((r) => r.data),
  getMatches: (id: string) => api.get(`/volunteers/${id}/matches`).then((r) => r.data),
  getApplications: (id: string) => api.get(`/volunteers/${id}/applications`).then((r) => r.data),
  browseProblems: (lat: number, lng: number, radius_km = 50) =>
    api.post(`/volunteers/browse-problems?lat=${lat}&lng=${lng}&radius_km=${radius_km}`).then((r) => r.data),
}

// NGOs
export const ngoApi = {
  create: (data: object) => api.post('/ngos/', data).then((r) => r.data),
  list: (status = 'approved') => api.get(`/ngos/?status=${status}`).then((r) => r.data),
  get: (id: string) => api.get(`/ngos/${id}`).then((r) => r.data),
  update: (id: string, data: object) => api.patch(`/ngos/${id}`, data).then((r) => r.data),
  dashboard: (id: string) => api.get(`/ngos/${id}/dashboard`).then((r) => r.data),
  volunteers: (id: string) => api.get(`/ngos/${id}/volunteers`).then((r) => r.data),
  applications: (id: string) => api.get(`/ngos/${id}/applications`).then((r) => r.data),
  decideApplication: (ngoId: string, volId: string, decision: string) =>
    api.post(`/ngos/${ngoId}/applications/${volId}/decide`, { decision }).then((r) => r.data),
  approve: (id: string) => api.post(`/ngos/${id}/approve`).then((r) => r.data),
  reject: (id: string) => api.post(`/ngos/${id}/reject`).then((r) => r.data),
}

// Problems
export const problemApi = {
  create: (data: object) => api.post('/problems/', data).then((r) => r.data),
  list: (params?: object) => api.get('/problems/', { params }).then((r) => r.data),
  nearby: (lat: number, lng: number, radius_km = 50, category?: string) =>
    api.get('/problems/nearby', { params: { lat, lng, radius_km, category } }).then((r) => r.data),
  get: (id: string) => api.get(`/problems/${id}`).then((r) => r.data),
  update: (id: string, data: object) => api.patch(`/problems/${id}`, data).then((r) => r.data),
  delete: (id: string) => api.delete(`/problems/${id}`).then((r) => r.data),
  upvote: (id: string) => api.post(`/problems/${id}/upvote`).then((r) => r.data),
  apply: (id: string) => api.post(`/problems/${id}/apply`).then((r) => r.data),
  resolve: (id: string) => api.post(`/problems/${id}/resolve`).then((r) => r.data),
  status: (id: string) => api.get(`/problems/${id}/status`).then((r) => r.data),
}

// Matching
export const matchingApi = {
  run: (problem_id: string) => api.post('/matching/run', null, { params: { problem_id } }).then((r) => r.data),
  results: (problem_id: string) => api.get(`/matching/results/${problem_id}`).then((r) => r.data),
  accept: (vol_id: string, prob_id: string) =>
    api.post(`/matching/assignments/${vol_id}/${prob_id}/accept`).then((r) => r.data),
  reject: (vol_id: string, prob_id: string) =>
    api.post(`/matching/assignments/${vol_id}/${prob_id}/reject`).then((r) => r.data),
  leave: (vol_id: string, prob_id: string, reason = '') =>
    api.post(`/matching/assignments/${vol_id}/${prob_id}/leave`, null, { params: { reason } }).then((r) => r.data),
}

// Donations
export const donationApi = {
  create: (data: object) => api.post('/donations/', data).then((r) => r.data),
  getDonorDonations: (donor_id: string) => api.get(`/donations/donor/${donor_id}`).then((r) => r.data),
  cancelAutopay: (donation_id: string) => api.delete(`/donations/${donation_id}/autopay`).then((r) => r.data),
  requestDisbursement: (data: object) => api.post('/disbursements/', data).then((r) => r.data),
  listDisbursements: () => api.get('/disbursements/').then((r) => r.data),
  approveDisbursement: (id: string) => api.post(`/disbursements/${id}/approve`).then((r) => r.data),
}

// Admin
export const adminApi = {
  stats: () => api.get('/admin/stats').then((r) => r.data),
  escalations: () => api.get('/admin/escalations').then((r) => r.data),
  flag: (entity_type: string, entity_id: string) =>
    api.post(`/admin/flag/${entity_type}/${entity_id}`).then((r) => r.data),
  suspend: (user_id: string) => api.post(`/admin/suspend/${user_id}`).then((r) => r.data),
  auditLog: () => api.get('/admin/audit-log').then((r) => r.data),
  trends: () => api.get('/admin/trends').then((r) => r.data),
  verifySkill: (vol_id: string, skill: string) =>
    api.post(`/admin/verify-skill/${vol_id}/${skill}`).then((r) => r.data),
  approveNGO: (id: string) => ngoApi.approve(id),
  rejectNGO: (id: string) => ngoApi.reject(id),
  pendingNGOs: () => ngoApi.list('pending'),
}

// Leaderboard
export const leaderboardApi = {
  volunteers: (live = false) => api.get(`/leaderboard/volunteers?live=${live}`).then((r) => r.data),
  ngos: (live = false) => api.get(`/leaderboard/ngos?live=${live}`).then((r) => r.data),
}

// Notifications
export const notificationApi = {
  list: () => api.get('/notifications/').then((r) => r.data),
  markRead: (id: string) => api.post(`/notifications/${id}/read`).then((r) => r.data),
}

// Attendance
export const attendanceApi = {
  mark: (data: object) => api.post('/attendance/', data).then((r) => r.data),
  getProblemAttendance: (problem_id: string) => api.get(`/attendance/problem/${problem_id}`).then((r) => r.data),
}

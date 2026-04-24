import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'

// Pages
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import VolunteerDashboard from './pages/VolunteerDashboard'
import NGODashboard from './pages/NGODashboard'
import AdminDashboard from './pages/AdminDashboard'
import DonorDashboard from './pages/DonorDashboard'
import FieldWorkerDashboard from './pages/FieldWorkerDashboard'
import CommunityDashboard from './pages/CommunityDashboard'
import CollegeDashboard from './pages/CollegeDashboard'
import LeaderboardPage from './pages/LeaderboardPage'
import ProblemDetailPage from './pages/ProblemDetailPage'
import NotFoundPage from './pages/NotFoundPage'

function RoleRouter() {
  const { user, loading } = useAuth()

  if (loading) return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600" />
    </div>
  )

  if (!user) return <Navigate to="/login" replace />

  const roleRoutes: Record<string, string> = {
    independent_volunteer: '/volunteer',
    ngo_volunteer: '/volunteer',
    ngo: '/ngo',
    ngo_core_member: '/ngo',
    super_admin: '/admin',
    donor: '/donor',
    field_worker: '/field',
    community_member: '/community',
    college: '/college',
  }

  return <Navigate to={roleRoutes[user.role] || '/login'} replace />
}

function ProtectedRoute({ children, roles }: { children: JSX.Element; roles?: string[] }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="min-h-screen flex items-center justify-center"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600" /></div>
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<RoleRouter />} />

          <Route path="/volunteer/*" element={
            <ProtectedRoute roles={['independent_volunteer', 'ngo_volunteer', 'ngo_core_member']}>
              <VolunteerDashboard />
            </ProtectedRoute>
          } />

          <Route path="/ngo/*" element={
            <ProtectedRoute roles={['ngo', 'ngo_core_member']}>
              <NGODashboard />
            </ProtectedRoute>
          } />

          <Route path="/admin/*" element={
            <ProtectedRoute roles={['super_admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          } />

          <Route path="/donor/*" element={
            <ProtectedRoute roles={['donor']}>
              <DonorDashboard />
            </ProtectedRoute>
          } />

          <Route path="/field/*" element={
            <ProtectedRoute roles={['field_worker']}>
              <FieldWorkerDashboard />
            </ProtectedRoute>
          } />

          <Route path="/community/*" element={
            <ProtectedRoute roles={['community_member']}>
              <CommunityDashboard />
            </ProtectedRoute>
          } />

          <Route path="/college/*" element={
            <ProtectedRoute roles={['college']}>
              <CollegeDashboard />
            </ProtectedRoute>
          } />

          <Route path="/leaderboard" element={<LeaderboardPage />} />
          <Route path="/problems/:id" element={<ProblemDetailPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

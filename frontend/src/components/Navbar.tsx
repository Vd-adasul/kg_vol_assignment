import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Bell, LogOut, User } from 'lucide-react'

const roleLabels: Record<string, string> = {
  independent_volunteer: 'Volunteer',
  ngo_volunteer: 'Volunteer',
  ngo: 'NGO',
  ngo_core_member: 'NGO Core',
  super_admin: 'Admin',
  donor: 'Donor',
  field_worker: 'Field Worker',
  community_member: 'Community',
  college: 'College',
}

export default function Navbar() {
  const { user, logout } = useAuth()

  return (
    <nav className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between sticky top-0 z-50">
      <Link to="/" className="text-xl font-bold text-blue-600">
        Vol<span className="text-green-600">Doner</span>
      </Link>

      <div className="flex items-center gap-4">
        <Link to="/leaderboard" className="text-sm text-gray-600 hover:text-blue-600">Leaderboard</Link>

        {user && (
          <>
            <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full font-medium">
              {roleLabels[user.role]}
            </span>
            <span className="text-sm text-gray-700 flex items-center gap-1">
              <User size={14} /> {user.email}
            </span>
            <button onClick={logout} className="text-gray-500 hover:text-red-500 transition-colors">
              <LogOut size={18} />
            </button>
          </>
        )}
      </div>
    </nav>
  )
}

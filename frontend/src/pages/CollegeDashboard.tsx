import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { problemApi } from '../services/api'
import Navbar from '../components/Navbar'
import ProblemCard from '../components/ProblemCard'
import { GraduationCap, Users, CheckSquare } from 'lucide-react'
import StatCard from '../components/StatCard'

type Tab = 'tasks' | 'members' | 'profile'

export default function CollegeDashboard() {
  const [tab, setTab] = useState<Tab>('tasks')
  const [openToWork, setOpenToWork] = useState(true)

  const { data: nearby = [] } = useQuery({
    queryKey: ['college-problems'],
    queryFn: () => problemApi.nearby(19.0760, 72.8777, 50),
    enabled: tab === 'tasks',
  })

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-5xl mx-auto p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
              <GraduationCap size={24} /> College / Club Dashboard
            </h1>
          </div>
          <label className="flex items-center gap-2 text-sm cursor-pointer">
            <div
              onClick={() => setOpenToWork(!openToWork)}
              className={`w-11 h-6 rounded-full transition-colors relative ${openToWork ? 'bg-green-500' : 'bg-gray-300'}`}
            >
              <div className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform ${openToWork ? 'translate-x-5' : ''}`} />
            </div>
            <span className={openToWork ? 'text-green-600 font-medium' : 'text-gray-500'}>
              {openToWork ? 'Open to Work' : 'Not Available'}
            </span>
          </label>
        </div>

        <div className="grid grid-cols-3 gap-4 mb-6">
          <StatCard label="Members" value={42} icon={<Users size={20} />} color="blue" />
          <StatCard label="Tasks Completed" value={8} icon={<CheckSquare size={20} />} color="green" />
          <StatCard label="Status" value={openToWork ? 'Active' : 'Inactive'} color={openToWork ? 'green' : 'orange'} />
        </div>

        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {(['tasks', 'members', 'profile'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t}
            </button>
          ))}
        </div>

        {tab === 'tasks' && (
          <div className="space-y-4">
            <h2 className="font-semibold text-gray-900">Available Tasks Nearby</h2>
            {nearby.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No tasks available nearby</div>
            ) : nearby.map((p: any) => (
              <ProblemCard key={p.id} problem={p} />
            ))}
          </div>
        )}

        {tab === 'members' && (
          <div className="card text-center py-12 text-gray-500">
            <Users size={32} className="mx-auto mb-3 opacity-30" />
            <p>Add members to your college/club from here.</p>
            <p className="text-xs mt-1">Member management coming in next version.</p>
          </div>
        )}

        {tab === 'profile' && (
          <div className="card">
            <h2 className="font-semibold text-gray-900 mb-4">College Profile</h2>
            <dl className="grid grid-cols-2 gap-4 text-sm">
              <div><dt className="text-gray-500">Type</dt><dd className="font-medium">Educational Institution</dd></div>
              <div><dt className="text-gray-500">Status</dt><dd className="font-medium">{openToWork ? 'Open to Work' : 'Unavailable'}</dd></div>
              <div><dt className="text-gray-500">Members</dt><dd className="font-medium">42</dd></div>
              <div><dt className="text-gray-500">Tasks Done</dt><dd className="font-medium">8</dd></div>
            </dl>
          </div>
        )}
      </div>
    </div>
  )
}

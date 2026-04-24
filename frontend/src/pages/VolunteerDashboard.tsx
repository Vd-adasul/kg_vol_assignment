import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../context/AuthContext'
import { volunteerApi, problemApi, matchingApi } from '../services/api'
import Navbar from '../components/Navbar'
import ProblemCard from '../components/ProblemCard'
import StatCard from '../components/StatCard'
import toast from 'react-hot-toast'
import { CheckCircle, Clock, Star, MapPin, Award } from 'lucide-react'

type Tab = 'overview' | 'matches' | 'browse' | 'profile'

export default function VolunteerDashboard() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('overview')
  const qc = useQueryClient()

  const volId = user?.neo4j_node_id

  const { data: volunteer } = useQuery({
    queryKey: ['volunteer', volId],
    queryFn: () => volunteerApi.get(volId!),
    enabled: !!volId,
  })

  const { data: matches = [] } = useQuery({
    queryKey: ['vol-matches', volId],
    queryFn: () => volunteerApi.getMatches(volId!),
    enabled: !!volId,
  })

  const { data: applications = [] } = useQuery({
    queryKey: ['vol-apps', volId],
    queryFn: () => volunteerApi.getApplications(volId!),
    enabled: !!volId,
  })

  const { data: nearby = [] } = useQuery({
    queryKey: ['nearby-problems'],
    queryFn: () => problemApi.nearby(28.6139, 77.2090, 100),
  })

  const upvoteMutation = useMutation({
    mutationFn: (id: string) => problemApi.upvote(id),
    onSuccess: () => { toast.success('Upvoted!'); qc.invalidateQueries({ queryKey: ['nearby-problems'] }) },
  })

  const applyMutation = useMutation({
    mutationFn: (id: string) => problemApi.apply(id),
    onSuccess: () => { toast.success('Application submitted!'); qc.invalidateQueries({ queryKey: ['vol-apps', volId] }) },
    onError: (err: any) => toast.error(err?.response?.data?.detail || 'Apply failed'),
  })

  const acceptMutation = useMutation({
    mutationFn: ({ vid, pid }: { vid: string; pid: string }) => matchingApi.accept(vid, pid),
    onSuccess: () => { toast.success('Assignment accepted!'); qc.invalidateQueries({ queryKey: ['vol-matches', volId] }) },
  })

  const isIndependent = user?.role === 'independent_volunteer'

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-6xl mx-auto p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {volunteer?.name || 'My Dashboard'}
              {isIndependent && <span className="ml-2 text-sm bg-green-100 text-green-700 px-2 py-0.5 rounded-full">Independent</span>}
            </h1>
            <p className="text-gray-500 text-sm">{user?.email}</p>
          </div>
          {volunteer && (
            <div className="text-right">
              <span className={`badge-${(volunteer.badges?.[0] || 'bronze').toLowerCase()}`}>
                {volunteer.badges?.[0] || 'Bronze'}
              </span>
              <p className="text-xs text-gray-500 mt-1">Reliability: {Math.round((volunteer.reliability_score || 0) * 100)}%</p>
            </div>
          )}
        </div>

        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {(['overview', 'matches', 'browse', 'profile'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t}
              {t === 'matches' && matches.length > 0 && (
                <span className="ml-1 bg-blue-600 text-white text-xs rounded-full px-1.5">{matches.length}</span>
              )}
            </button>
          ))}
        </div>

        {tab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard label="Tasks Completed" value={volunteer?.tasks_completed || 0} icon={<CheckCircle size={20} />} color="green" />
              <StatCard label="Hours Volunteered" value={volunteer?.hours_total || 0} icon={<Clock size={20} />} color="blue" />
              <StatCard label="Active Tasks" value={volunteer?.active_assignments || 0} icon={<Star size={20} />} color="orange" />
              <StatCard label="Reliability Score" value={`${Math.round((volunteer?.reliability_score || 0) * 100)}%`} icon={<Award size={20} />} color="purple" />
            </div>

            <div className="card">
              <h2 className="font-semibold text-gray-900 mb-3">My Skills</h2>
              <div className="flex flex-wrap gap-2">
                {(volunteer?.skills || []).map((s: any) => (
                  <span key={s.name} className={`text-sm px-3 py-1 rounded-full ${s.verified ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
                    {s.name} {s.verified && '✓'}
                  </span>
                ))}
                {(!volunteer?.skills || volunteer.skills.length === 0) && (
                  <p className="text-sm text-gray-500">No skills added yet</p>
                )}
              </div>
            </div>

            {applications.length > 0 && (
              <div className="card">
                <h2 className="font-semibold text-gray-900 mb-3">My Applications</h2>
                <div className="space-y-2">
                  {applications.map((a: any) => (
                    <div key={a.problem_id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                      <p className="text-sm font-medium">{a.problem_id}</p>
                      <span className={`text-xs px-2 py-0.5 rounded-full ${a.status === 'pending_ngo_approval' ? 'bg-yellow-100 text-yellow-700' : 'bg-green-100 text-green-700'}`}>
                        {a.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {tab === 'matches' && (
          <div className="space-y-4">
            <h2 className="font-semibold text-gray-900">Matched Tasks</h2>
            {matches.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No matches yet. Check back soon!</div>
            ) : matches.map((m: any) => (
              <div key={m.problem_id} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{m.title}</p>
                    <p className="text-xs text-gray-500">{m.category} • {m.urgency} • Score: {(m.score * 100).toFixed(0)}%</p>
                  </div>
                  <div className="flex gap-2">
                    {m.assignment_status === 'assigned' && (
                      <>
                        <button
                          onClick={() => acceptMutation.mutate({ vid: volId!, pid: m.problem_id })}
                          className="btn-success py-1 px-3 text-sm"
                        >Accept</button>
                        <button
                          onClick={() => matchingApi.reject(volId!, m.problem_id).then(() => { toast.success('Rejected'); qc.invalidateQueries({ queryKey: ['vol-matches'] }) })}
                          className="btn-danger py-1 px-3 text-sm"
                        >Decline</button>
                      </>
                    )}
                    {m.assignment_status !== 'assigned' && (
                      <span className="text-xs bg-blue-100 text-blue-700 px-2 py-1 rounded-full">{m.assignment_status}</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'browse' && (
          <div className="space-y-4">
            <h2 className="font-semibold text-gray-900">Problems Near You</h2>
            {nearby.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No problems found nearby</div>
            ) : nearby.map((p: any) => (
              <ProblemCard
                key={p.id}
                problem={p}
                onUpvote={(id) => upvoteMutation.mutate(id)}
                showApply={isIndependent}
                onApply={(id) => applyMutation.mutate(id)}
              />
            ))}
          </div>
        )}

        {tab === 'profile' && volunteer && (
          <div className="card">
            <h2 className="font-semibold text-gray-900 mb-4">My Profile</h2>
            <dl className="grid grid-cols-2 gap-4 text-sm">
              <div><dt className="text-gray-500">Name</dt><dd className="font-medium">{volunteer.name}</dd></div>
              <div><dt className="text-gray-500">Email</dt><dd className="font-medium">{volunteer.email}</dd></div>
              <div><dt className="text-gray-500">Type</dt><dd className="font-medium">{isIndependent ? 'Independent' : 'NGO-Affiliated'}</dd></div>
              <div><dt className="text-gray-500">Travel Radius</dt><dd className="font-medium">{volunteer.radius_km} km</dd></div>
              <div><dt className="text-gray-500">Verified</dt><dd className="font-medium">{volunteer.verified ? 'Yes' : 'Pending'}</dd></div>
              <div><dt className="text-gray-500">Joined</dt><dd className="font-medium">{new Date(volunteer.created_at).toLocaleDateString()}</dd></div>
            </dl>
          </div>
        )}
      </div>
    </div>
  )
}

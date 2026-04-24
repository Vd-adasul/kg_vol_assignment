import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { problemApi, matchingApi } from '../services/api'
import Navbar from '../components/Navbar'
import { useAuth } from '../context/AuthContext'
import toast from 'react-hot-toast'
import { MapPin, Users, Clock, AlertTriangle } from 'lucide-react'

const urgencyBg: Record<string, string> = {
  low: 'bg-green-100 text-green-700',
  medium: 'bg-yellow-100 text-yellow-700',
  high: 'bg-orange-100 text-orange-700',
  critical: 'bg-red-100 text-red-700',
}

export default function ProblemDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()
  const qc = useQueryClient()

  const { data: problem, isLoading } = useQuery({
    queryKey: ['problem', id],
    queryFn: () => problemApi.get(id!),
    enabled: !!id,
  })

  const { data: candidates = [] } = useQuery({
    queryKey: ['matching', id],
    queryFn: () => matchingApi.results(id!),
    enabled: !!id,
    select: (d) => d.candidates || [],
  })

  const upvoteMutation = useMutation({
    mutationFn: () => problemApi.upvote(id!),
    onSuccess: () => { toast.success('Upvoted!'); qc.invalidateQueries({ queryKey: ['problem', id] }) },
  })

  const applyMutation = useMutation({
    mutationFn: () => problemApi.apply(id!),
    onSuccess: () => toast.success('Application submitted!'),
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  if (isLoading) return (
    <div className="min-h-screen bg-gray-50"><Navbar /><div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div></div>
  )

  if (!problem) return (
    <div className="min-h-screen bg-gray-50"><Navbar /><div className="max-w-4xl mx-auto p-6"><p className="text-gray-500">Problem not found</p></div></div>
  )

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-4xl mx-auto p-6 space-y-6">
        <div className="card">
          <div className="flex items-start justify-between mb-3">
            <h1 className="text-2xl font-bold text-gray-900">{problem.title}</h1>
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${urgencyBg[problem.urgency] || 'bg-gray-100'}`}>
              {problem.urgency}
            </span>
          </div>

          <p className="text-gray-600 mb-4">{problem.description}</p>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4 text-sm">
            <div className="flex items-center gap-2 text-gray-600">
              <AlertTriangle size={16} /> {problem.category}
            </div>
            <div className="flex items-center gap-2 text-gray-600">
              <Users size={16} /> {problem.slots_open} slots
            </div>
            <div className="flex items-center gap-2 text-gray-600">
              <MapPin size={16} /> {problem.lat?.toFixed(2)}, {problem.lng?.toFixed(2)}
            </div>
            <div className="flex items-center gap-2 text-gray-600">
              <Clock size={16} /> {problem.estimated_days ? `${problem.estimated_days} days` : 'TBD'}
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mb-4">
            {(problem.skills_needed || []).map((s: string) => (
              <span key={s} className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded-full">{s}</span>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <span className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded-full">
              Status: {problem.status}
            </span>
            <span className="text-xs text-gray-500">Priority: {problem.priority_score?.toFixed(1)}</span>
            <button onClick={() => upvoteMutation.mutate()} className="btn-secondary text-sm py-1 px-3">
              ▲ {problem.upvote_count || 0}
            </button>
            {user?.role === 'independent_volunteer' && (
              <button onClick={() => applyMutation.mutate()} className="btn-primary text-sm py-1 px-3">
                Apply
              </button>
            )}
          </div>
        </div>

        {candidates.length > 0 && (
          <div className="card">
            <h2 className="font-semibold text-gray-900 mb-3">Matched Volunteers</h2>
            <div className="space-y-2">
              {candidates.map((c: any) => (
                <div key={c.volunteer_id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium text-gray-900">{c.volunteer_name || c.volunteer_id}</p>
                    <p className="text-xs text-gray-500">
                      Skill match: {(c.skill_ratio * 100).toFixed(0)}% •
                      Proximity: {(c.proximity_score * 100).toFixed(0)}% •
                      Reliability: {(c.reliability * 100).toFixed(0)}%
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="font-bold text-blue-600">{(c.score * 100).toFixed(0)}%</p>
                    <p className="text-xs text-gray-400">{c.dist_km?.toFixed(1)} km away</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

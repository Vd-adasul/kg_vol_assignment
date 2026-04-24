import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../context/AuthContext'
import { ngoApi, problemApi, matchingApi } from '../services/api'
import Navbar from '../components/Navbar'
import ProblemCard from '../components/ProblemCard'
import StatCard from '../components/StatCard'
import toast from 'react-hot-toast'
import { Users, AlertTriangle, DollarSign, CheckCircle, Plus } from 'lucide-react'

type Tab = 'dashboard' | 'problems' | 'volunteers' | 'applications' | 'create_problem'

export default function NGODashboard() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('dashboard')
  const [newProblem, setNewProblem] = useState({
    title: '', description: '', lat: 28.6139, lng: 77.2090,
    slots_open: 2, urgency: 'high', skills_needed: '' as string,
  })
  const qc = useQueryClient()
  const ngoId = user?.neo4j_node_id

  const { data: dashboard } = useQuery({
    queryKey: ['ngo-dashboard', ngoId],
    queryFn: () => ngoApi.dashboard(ngoId!),
    enabled: !!ngoId,
  })

  const { data: volunteers = [] } = useQuery({
    queryKey: ['ngo-volunteers', ngoId],
    queryFn: () => ngoApi.volunteers(ngoId!),
    enabled: !!ngoId && tab === 'volunteers',
  })

  const { data: applications = [] } = useQuery({
    queryKey: ['ngo-applications', ngoId],
    queryFn: () => ngoApi.applications(ngoId!),
    enabled: !!ngoId && tab === 'applications',
  })

  const { data: problems = [] } = useQuery({
    queryKey: ['ngo-problems', ngoId],
    queryFn: () => problemApi.list({ ngo_id: ngoId }),
    enabled: !!ngoId && tab === 'problems',
  })

  const createProblemMutation = useMutation({
    mutationFn: (data: any) => problemApi.create(data),
    onSuccess: () => {
      toast.success('Problem created and queued for matching!')
      setTab('problems')
      qc.invalidateQueries({ queryKey: ['ngo-problems'] })
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  const decideMutation = useMutation({
    mutationFn: ({ volId, decision }: { volId: string; decision: string }) =>
      ngoApi.decideApplication(ngoId!, volId, decision),
    onSuccess: () => { toast.success('Decision recorded'); qc.invalidateQueries({ queryKey: ['ngo-applications'] }) },
  })

  const matchMutation = useMutation({
    mutationFn: (pid: string) => matchingApi.run(pid),
    onSuccess: (data) => toast.success(`Matched ${data.assigned_count} volunteers`),
  })

  const handleCreateProblem = (e: React.FormEvent) => {
    e.preventDefault()
    createProblemMutation.mutate({
      ...newProblem,
      skills_needed: newProblem.skills_needed.split(',').map((s) => s.trim()).filter(Boolean),
    })
  }

  const ngo = dashboard?.ngo

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-6xl mx-auto p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{ngo?.name || 'NGO Dashboard'}</h1>
            <p className="text-sm text-gray-500">{ngo?.region} • {ngo?.status}</p>
          </div>
          <button onClick={() => setTab('create_problem')} className="btn-primary flex items-center gap-2">
            <Plus size={16} /> New Problem
          </button>
        </div>

        <div className="flex gap-2 mb-6 border-b border-gray-200 overflow-x-auto">
          {(['dashboard', 'problems', 'volunteers', 'applications'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize whitespace-nowrap transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t.replace('_', ' ')}
              {t === 'applications' && applications.length > 0 && (
                <span className="ml-1 bg-orange-500 text-white text-xs rounded-full px-1.5">{applications.length}</span>
              )}
            </button>
          ))}
        </div>

        {tab === 'dashboard' && dashboard && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard label="Active Problems" value={dashboard.active_problems} icon={<AlertTriangle size={20} />} color="orange" />
              <StatCard label="Total Volunteers" value={dashboard.total_volunteers} icon={<Users size={20} />} color="blue" />
              <StatCard label="Problems Resolved" value={dashboard.problems_resolved} icon={<CheckCircle size={20} />} color="green" />
              <StatCard label="Funds Available" value={`₹${dashboard.funds_available?.toLocaleString()}`} icon={<DollarSign size={20} />} color="purple" />
            </div>
          </div>
        )}

        {tab === 'problems' && (
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h2 className="font-semibold text-gray-900">Our Problems</h2>
            </div>
            {problems.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No problems yet. Create one!</div>
            ) : problems.map((p: any) => (
              <div key={p.id} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{p.title}</p>
                    <p className="text-xs text-gray-500">{p.category} • {p.urgency} • {p.status} • {p.slots_open} slots</p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => matchMutation.mutate(p.id)}
                      className="btn-secondary text-xs py-1 px-3"
                    >Re-match</button>
                    <button
                      onClick={() => problemApi.resolve(p.id).then(() => { toast.success('Resolved!'); qc.invalidateQueries({ queryKey: ['ngo-problems'] }) })}
                      className="btn-success text-xs py-1 px-3"
                    >Resolve</button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'volunteers' && (
          <div className="space-y-3">
            <h2 className="font-semibold text-gray-900">Our Volunteers</h2>
            {volunteers.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No volunteers yet</div>
            ) : volunteers.map((v: any) => (
              <div key={v.id} className="card flex items-center justify-between">
                <div>
                  <p className="font-medium text-gray-900">{v.name}</p>
                  <p className="text-xs text-gray-500">
                    Reliability: {Math.round((v.reliability || 0) * 100)}% •
                    Tasks: {v.tasks} •
                    Active: {v.active}
                  </p>
                </div>
                <span className={`badge-${(v.badge || 'bronze').toLowerCase()}`}>{v.badge}</span>
              </div>
            ))}
          </div>
        )}

        {tab === 'applications' && (
          <div className="space-y-3">
            <h2 className="font-semibold text-gray-900">Independent Volunteer Applications</h2>
            {applications.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No pending applications</div>
            ) : applications.map((a: any) => (
              <div key={`${a.volunteer_id}-${a.problem_id}`} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{a.volunteer_name}</p>
                    <p className="text-xs text-gray-500">
                      {a.email} • Reliability: {Math.round((a.reliability || 0) * 100)}% •
                      For: {a.problem_title}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => decideMutation.mutate({ volId: a.volunteer_id, decision: 'approve' })}
                      className="btn-success text-xs py-1 px-3"
                    >Approve</button>
                    <button
                      onClick={() => decideMutation.mutate({ volId: a.volunteer_id, decision: 'reject' })}
                      className="btn-danger text-xs py-1 px-3"
                    >Reject</button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'create_problem' && (
          <div className="card max-w-2xl">
            <h2 className="font-semibold text-gray-900 mb-4">Create New Problem</h2>
            <form onSubmit={handleCreateProblem} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
                <input
                  required value={newProblem.title}
                  onChange={(e) => setNewProblem({ ...newProblem, title: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  required rows={4} value={newProblem.description}
                  onChange={(e) => setNewProblem({ ...newProblem, description: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Detailed description — Ollama will extract skills and category automatically"
                />
              </div>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Urgency</label>
                  <select
                    value={newProblem.urgency}
                    onChange={(e) => setNewProblem({ ...newProblem, urgency: e.target.value })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  >
                    {['low', 'medium', 'high', 'critical'].map((u) => (
                      <option key={u} value={u}>{u}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Slots Needed</label>
                  <input
                    type="number" min={1} value={newProblem.slots_open}
                    onChange={(e) => setNewProblem({ ...newProblem, slots_open: parseInt(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Skills (comma-sep)</label>
                  <input
                    value={newProblem.skills_needed}
                    onChange={(e) => setNewProblem({ ...newProblem, skills_needed: e.target.value })}
                    placeholder="First Aid, Teaching"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Latitude</label>
                  <input
                    type="number" step="0.0001" value={newProblem.lat}
                    onChange={(e) => setNewProblem({ ...newProblem, lat: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Longitude</label>
                  <input
                    type="number" step="0.0001" value={newProblem.lng}
                    onChange={(e) => setNewProblem({ ...newProblem, lng: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  />
                </div>
              </div>
              <div className="flex gap-3">
                <button type="submit" disabled={createProblemMutation.isPending} className="btn-primary">
                  {createProblemMutation.isPending ? 'Creating...' : 'Create Problem'}
                </button>
                <button type="button" onClick={() => setTab('problems')} className="btn-secondary">Cancel</button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  )
}

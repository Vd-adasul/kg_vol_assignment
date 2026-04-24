import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { problemApi } from '../services/api'
import Navbar from '../components/Navbar'
import ProblemCard from '../components/ProblemCard'
import toast from 'react-hot-toast'
import { MapPin, PlusCircle } from 'lucide-react'
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from 'recharts'

type Tab = 'map' | 'report' | 'mine'

const COLORS = ['#2563eb', '#16a34a', '#d97706', '#dc2626', '#7c3aed', '#0891b2']

export default function CommunityDashboard() {
  const [tab, setTab] = useState<Tab>('map')
  const [report, setReport] = useState({ title: '', description: '', lat: 28.6139, lng: 77.2090, urgency: 'medium' })
  const qc = useQueryClient()

  const { data: problems = [] } = useQuery({
    queryKey: ['community-problems'],
    queryFn: () => problemApi.nearby(28.6139, 77.2090, 100),
  })

  const reportMutation = useMutation({
    mutationFn: (data: object) => problemApi.create(data),
    onSuccess: () => { toast.success('Problem reported! Thank you.'); setTab('map'); qc.invalidateQueries({ queryKey: ['community-problems'] }) },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  const upvoteMutation = useMutation({
    mutationFn: (id: string) => problemApi.upvote(id),
    onSuccess: () => { toast.success('Upvoted!'); qc.invalidateQueries({ queryKey: ['community-problems'] }) },
  })

  const categoryData = problems.reduce((acc: any, p: any) => {
    const existing = acc.find((a: any) => a.name === p.category)
    if (existing) existing.value += 1
    else acc.push({ name: p.category || 'Other', value: 1 })
    return acc
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Community Dashboard</h1>

        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {(['map', 'report', 'mine'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t === 'map' ? 'Problems Near Me' : t === 'report' ? 'Report Problem' : 'My Reports'}
            </button>
          ))}
        </div>

        {tab === 'map' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h2 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                  <MapPin size={16} /> Problems Near You ({problems.length})
                </h2>
                <div className="space-y-3 max-h-[500px] overflow-y-auto pr-1">
                  {problems.map((p: any) => (
                    <ProblemCard key={p.id} problem={p} onUpvote={(id) => upvoteMutation.mutate(id)} />
                  ))}
                  {problems.length === 0 && (
                    <div className="card text-center py-10 text-gray-500">No problems reported nearby</div>
                  )}
                </div>
              </div>

              <div className="card">
                <h2 className="font-semibold text-gray-900 mb-3">Problems by Category</h2>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie data={categoryData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                      {categoryData.map((_: any, i: number) => (
                        <Cell key={i} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}

        {tab === 'report' && (
          <div className="card max-w-lg">
            <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <PlusCircle size={18} /> Report a Problem
            </h2>
            <form
              onSubmit={(e) => { e.preventDefault(); reportMutation.mutate({ ...report, source: 'form', slots_open: 1 }) }}
              className="space-y-4"
            >
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">What's the problem?</label>
                <input
                  required value={report.title}
                  onChange={(e) => setReport({ ...report, title: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  placeholder="e.g. Broken water pipe in sector 4"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Tell us more</label>
                <textarea
                  required rows={3} value={report.description}
                  onChange={(e) => setReport({ ...report, description: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  placeholder="Who is affected, how bad is it?"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">How urgent?</label>
                <select
                  value={report.urgency}
                  onChange={(e) => setReport({ ...report, urgency: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  {['low', 'medium', 'high', 'critical'].map((u) => (
                    <option key={u} value={u}>{u}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Latitude</label>
                  <input type="number" step="0.0001" value={report.lat}
                    onChange={(e) => setReport({ ...report, lat: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Longitude</label>
                  <input type="number" step="0.0001" value={report.lng}
                    onChange={(e) => setReport({ ...report, lng: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2" />
                </div>
              </div>
              <button type="submit" disabled={reportMutation.isPending} className="btn-primary w-full">
                {reportMutation.isPending ? 'Submitting...' : 'Submit Report'}
              </button>
            </form>
          </div>
        )}

        {tab === 'mine' && (
          <div className="card text-center py-12 text-gray-500">
            <p>Your reported problems will appear here.</p>
          </div>
        )}
      </div>
    </div>
  )
}

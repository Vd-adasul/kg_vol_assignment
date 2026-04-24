import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { adminApi } from '../services/api'
import Navbar from '../components/Navbar'
import StatCard from '../components/StatCard'
import toast from 'react-hot-toast'
import { Users, Building2, AlertTriangle, DollarSign, ShieldAlert, BarChart3 } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'

type Tab = 'overview' | 'escalations' | 'ngos' | 'audit' | 'trends'

export default function AdminDashboard() {
  const [tab, setTab] = useState<Tab>('overview')
  const qc = useQueryClient()

  const { data: stats } = useQuery({ queryKey: ['admin-stats'], queryFn: adminApi.stats })
  const { data: escalations = [] } = useQuery({
    queryKey: ['admin-escalations'], queryFn: adminApi.escalations,
    enabled: tab === 'escalations',
  })
  const { data: pendingNGOs = [] } = useQuery({
    queryKey: ['pending-ngos'], queryFn: adminApi.pendingNGOs,
    enabled: tab === 'ngos',
  })
  const { data: auditLogs = [] } = useQuery({
    queryKey: ['audit-log'], queryFn: adminApi.auditLog,
    enabled: tab === 'audit',
  })
  const { data: trends = [] } = useQuery({
    queryKey: ['trends'], queryFn: adminApi.trends,
    enabled: tab === 'trends',
  })

  const approveMutation = useMutation({
    mutationFn: (id: string) => adminApi.approveNGO(id),
    onSuccess: () => { toast.success('NGO approved!'); qc.invalidateQueries({ queryKey: ['pending-ngos'] }) },
  })
  const rejectMutation = useMutation({
    mutationFn: (id: string) => adminApi.rejectNGO(id),
    onSuccess: () => { toast.success('NGO rejected'); qc.invalidateQueries({ queryKey: ['pending-ngos'] }) },
  })

  const urgencyColor: Record<string, string> = {
    low: 'text-green-600', medium: 'text-yellow-600', high: 'text-orange-600', critical: 'text-red-600'
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Super Admin Dashboard</h1>

        <div className="flex gap-2 mb-6 border-b border-gray-200 overflow-x-auto">
          {(['overview', 'escalations', 'ngos', 'audit', 'trends'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize whitespace-nowrap transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t}
              {t === 'ngos' && pendingNGOs.length > 0 && (
                <span className="ml-1 bg-red-500 text-white text-xs rounded-full px-1.5">{pendingNGOs.length}</span>
              )}
              {t === 'escalations' && escalations.length > 0 && (
                <span className="ml-1 bg-orange-500 text-white text-xs rounded-full px-1.5">{escalations.length}</span>
              )}
            </button>
          ))}
        </div>

        {tab === 'overview' && stats && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              <StatCard label="Volunteers" value={stats.volunteers} icon={<Users size={20} />} color="blue" />
              <StatCard label="NGOs" value={stats.ngos} icon={<Building2 size={20} />} color="green" />
              <StatCard label="Total Problems" value={stats.problems} icon={<AlertTriangle size={20} />} color="orange" />
              <StatCard label="Active Problems" value={stats.active_problems} icon={<ShieldAlert size={20} />} color="red" />
              <StatCard label="Total Donated" value={`₹${(stats.total_donated || 0).toLocaleString()}`} icon={<DollarSign size={20} />} color="purple" />
            </div>
          </div>
        )}

        {tab === 'escalations' && (
          <div className="space-y-3">
            <h2 className="font-semibold text-gray-900">Escalated Problems (24h+ unstaffed)</h2>
            {escalations.length === 0 ? (
              <div className="card text-center py-10 text-green-600">No escalations. All problems are staffed!</div>
            ) : escalations.map((e: any) => (
              <div key={e.id} className="card border-l-4 border-red-500">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{e.title}</p>
                    <p className="text-xs text-gray-500">{e.category} • Priority: {e.priority_score}</p>
                    <p className={`text-xs font-semibold ${urgencyColor[e.urgency]}`}>{e.urgency.toUpperCase()}</p>
                  </div>
                  <span className="text-xs bg-red-100 text-red-700 px-2 py-1 rounded-full">ESCALATED</span>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'ngos' && (
          <div className="space-y-3">
            <h2 className="font-semibold text-gray-900">Pending NGO Registrations</h2>
            {pendingNGOs.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No pending NGO approvals</div>
            ) : pendingNGOs.map((n: any) => (
              <div key={n.id} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">{n.name}</p>
                    <p className="text-xs text-gray-500">Reg: {n.registration_no} • {n.region} • {n.contact_email}</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => approveMutation.mutate(n.id)} className="btn-success text-xs py-1 px-3">Approve</button>
                    <button onClick={() => rejectMutation.mutate(n.id)} className="btn-danger text-xs py-1 px-3">Reject</button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {tab === 'audit' && (
          <div className="space-y-2">
            <h2 className="font-semibold text-gray-900">Audit Log</h2>
            <div className="card overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="pb-2">Action</th>
                    <th className="pb-2">Entity</th>
                    <th className="pb-2">Entity ID</th>
                    <th className="pb-2">Time</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((l: any) => (
                    <tr key={l.id} className="border-b border-gray-50 hover:bg-gray-50">
                      <td className="py-2 font-medium text-gray-900">{l.action}</td>
                      <td className="py-2 text-gray-600">{l.entity_type}</td>
                      <td className="py-2 text-gray-400 font-mono text-xs">{l.entity_id?.slice(0, 12)}...</td>
                      <td className="py-2 text-gray-400">{new Date(l.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {auditLogs.length === 0 && <p className="text-center text-gray-500 py-6">No audit entries</p>}
            </div>
          </div>
        )}

        {tab === 'trends' && (
          <div className="space-y-4">
            <h2 className="font-semibold text-gray-900">Problem Trends by Category</h2>
            <div className="card">
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={trends}>
                  <XAxis dataKey="category" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {trends.map((t: any) => (
                <div key={`${t.category}-${t.status}`} className="card py-3">
                  <p className="font-medium text-gray-900">{t.category}</p>
                  <p className="text-xs text-gray-500">{t.status} • {t.count} problems</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

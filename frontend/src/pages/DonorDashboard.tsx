import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../context/AuthContext'
import { donationApi, problemApi } from '../services/api'
import Navbar from '../components/Navbar'
import StatCard from '../components/StatCard'
import toast from 'react-hot-toast'
import { DollarSign, Heart, RefreshCw } from 'lucide-react'

type Tab = 'overview' | 'donate' | 'history'

export default function DonorDashboard() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('overview')
  const [form, setForm] = useState({ target: 'problem', id: '', amount: '', recurring: false, frequency: 'monthly' })
  const qc = useQueryClient()

  const { data: donations = [] } = useQuery({
    queryKey: ['donor-donations', user?.id],
    queryFn: () => donationApi.getDonorDonations(user!.id),
    enabled: !!user?.id,
  })

  const { data: problems = [] } = useQuery({
    queryKey: ['all-problems'],
    queryFn: () => problemApi.list({ status: 'verified', limit: 20 }),
    enabled: tab === 'donate',
  })

  const donateMutation = useMutation({
    mutationFn: (data: object) => donationApi.create(data),
    onSuccess: () => {
      toast.success('Donation successful! Funds held in escrow.')
      qc.invalidateQueries({ queryKey: ['donor-donations'] })
      setTab('history')
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Donation failed'),
  })

  const cancelAutopay = useMutation({
    mutationFn: (id: string) => donationApi.cancelAutopay(id),
    onSuccess: () => { toast.success('Autopay cancelled'); qc.invalidateQueries({ queryKey: ['donor-donations'] }) },
  })

  const totalDonated = donations.reduce((s: number, d: any) => s + d.amount, 0)
  const activeDonations = donations.filter((d: any) => d.status === 'held').length

  const handleDonate = (e: React.FormEvent) => {
    e.preventDefault()
    const payload: any = {
      amount: parseFloat(form.amount),
      recurring: form.recurring,
      frequency: form.recurring ? form.frequency : undefined,
    }
    if (form.target === 'problem') payload.problem_id = form.id
    else payload.ngo_id = form.id
    donateMutation.mutate(payload)
  }

  const statusColor: Record<string, string> = {
    held: 'bg-yellow-100 text-yellow-700',
    disbursed: 'bg-green-100 text-green-700',
    refunded: 'bg-gray-100 text-gray-700',
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-4xl mx-auto p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Donor Dashboard</h1>

        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {(['overview', 'donate', 'history'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t}
            </button>
          ))}
        </div>

        {tab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-3 gap-4">
              <StatCard label="Total Donated" value={`₹${totalDonated.toLocaleString()}`} icon={<DollarSign size={20} />} color="green" />
              <StatCard label="Active Donations" value={activeDonations} icon={<Heart size={20} />} color="red" />
              <StatCard label="Recurring" value={donations.filter((d: any) => d.recurring).length} icon={<RefreshCw size={20} />} color="blue" />
            </div>

            <div className="card">
              <h2 className="font-semibold text-gray-900 mb-3">Recent Donations</h2>
              {donations.slice(0, 5).map((d: any) => (
                <div key={d.id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                  <div>
                    <p className="text-sm font-medium">{d.problem_id ? `Problem: ${d.problem_id}` : `NGO: ${d.ngo_id}`}</p>
                    <p className="text-xs text-gray-500">{new Date(d.created_at).toLocaleDateString()}</p>
                  </div>
                  <div className="text-right">
                    <p className="font-semibold text-gray-900">₹{d.amount.toLocaleString()}</p>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${statusColor[d.status] || 'bg-gray-100'}`}>{d.status}</span>
                  </div>
                </div>
              ))}
              {donations.length === 0 && <p className="text-sm text-gray-500">No donations yet</p>}
            </div>

            <button onClick={() => setTab('donate')} className="btn-primary w-full text-center">
              Make a Donation
            </button>
          </div>
        )}

        {tab === 'donate' && (
          <div className="card max-w-lg">
            <h2 className="font-semibold text-gray-900 mb-4">Make a Donation</h2>
            <form onSubmit={handleDonate} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Donate To</label>
                <select
                  value={form.target}
                  onChange={(e) => setForm({ ...form, target: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="problem">Specific Problem</option>
                  <option value="ngo">NGO</option>
                </select>
              </div>

              {form.target === 'problem' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Select Problem</label>
                  <select
                    value={form.id}
                    onChange={(e) => setForm({ ...form, id: e.target.value })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                    required
                  >
                    <option value="">-- Select --</option>
                    {problems.map((p: any) => (
                      <option key={p.id} value={p.id}>{p.title} ({p.urgency})</option>
                    ))}
                  </select>
                </div>
              )}

              {form.target === 'ngo' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">NGO ID</label>
                  <input
                    value={form.id}
                    onChange={(e) => setForm({ ...form, id: e.target.value })}
                    placeholder="e.g. ngo_sewa"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                    required
                  />
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Amount (₹)</label>
                <input
                  type="number" min="1" required
                  value={form.amount}
                  onChange={(e) => setForm({ ...form, amount: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  placeholder="500"
                />
              </div>

              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={form.recurring}
                  onChange={(e) => setForm({ ...form, recurring: e.target.checked })}
                />
                Set up recurring donation (Autopay)
              </label>

              {form.recurring && (
                <select
                  value={form.frequency}
                  onChange={(e) => setForm({ ...form, frequency: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="monthly">Monthly</option>
                  <option value="weekly">Weekly</option>
                </select>
              )}

              <button type="submit" disabled={donateMutation.isPending} className="btn-primary w-full">
                {donateMutation.isPending ? 'Processing...' : 'Donate Now'}
              </button>
              <p className="text-xs text-gray-400 text-center">Funds are held in escrow until disbursed by NGO + approved by admin</p>
            </form>
          </div>
        )}

        {tab === 'history' && (
          <div className="space-y-3">
            <h2 className="font-semibold text-gray-900">Donation History</h2>
            {donations.length === 0 ? (
              <div className="card text-center py-10 text-gray-500">No donations yet</div>
            ) : donations.map((d: any) => (
              <div key={d.id} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-gray-900">₹{d.amount.toLocaleString()}</p>
                    <p className="text-xs text-gray-500">
                      {d.problem_id ? `Problem: ${d.problem_id}` : `NGO: ${d.ngo_id}`} •
                      {new Date(d.created_at).toLocaleDateString()}
                      {d.recurring && ` • ${d.frequency} autopay`}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`text-xs px-2 py-0.5 rounded-full ${statusColor[d.status] || 'bg-gray-100'}`}>{d.status}</span>
                    {d.recurring && (
                      <button
                        onClick={() => cancelAutopay.mutate(d.id)}
                        className="text-xs text-red-500 hover:text-red-700"
                      >Cancel autopay</button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

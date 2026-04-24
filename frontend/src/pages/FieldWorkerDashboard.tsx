import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../context/AuthContext'
import { problemApi, attendanceApi } from '../services/api'
import Navbar from '../components/Navbar'
import toast from 'react-hot-toast'
import { ClipboardCheck, Plus } from 'lucide-react'

type Tab = 'attendance' | 'report_problem'

export default function FieldWorkerDashboard() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('attendance')
  const [selectedProblem, setSelectedProblem] = useState('')
  const [attendanceList, setAttendanceList] = useState<Array<{ vol_id: string; present: boolean }>>([])
  const [newReport, setNewReport] = useState({ title: '', description: '', lat: 28.6139, lng: 77.2090, urgency: 'high' })
  const qc = useQueryClient()

  const { data: problems = [] } = useQuery({
    queryKey: ['field-problems'],
    queryFn: () => problemApi.list({ status: 'active', limit: 30 }),
  })

  const { data: attendance = [] } = useQuery({
    queryKey: ['attendance', selectedProblem],
    queryFn: () => attendanceApi.getProblemAttendance(selectedProblem),
    enabled: !!selectedProblem,
  })

  const markMutation = useMutation({
    mutationFn: (data: object) => attendanceApi.mark(data),
    onSuccess: () => { toast.success('Attendance marked'); qc.invalidateQueries({ queryKey: ['attendance', selectedProblem] }) },
  })

  const reportMutation = useMutation({
    mutationFn: (data: object) => problemApi.create(data),
    onSuccess: () => { toast.success('Problem reported!'); setTab('attendance') },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'Failed'),
  })

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-4xl mx-auto p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Field Worker Dashboard</h1>

        <div className="flex gap-2 mb-6 border-b border-gray-200">
          {(['attendance', 'report_problem'] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-px ${tab === t ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'}`}
            >
              {t.replace('_', ' ')}
            </button>
          ))}
        </div>

        {tab === 'attendance' && (
          <div className="space-y-4">
            <div className="card">
              <label className="block text-sm font-medium text-gray-700 mb-2">Select Active Problem</label>
              <select
                value={selectedProblem}
                onChange={(e) => setSelectedProblem(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
              >
                <option value="">-- Select a problem --</option>
                {problems.map((p: any) => (
                  <option key={p.id} value={p.id}>{p.title}</option>
                ))}
              </select>
            </div>

            {selectedProblem && attendance.length > 0 && (
              <div className="card">
                <h2 className="font-semibold text-gray-900 mb-3 flex items-center gap-2">
                  <ClipboardCheck size={18} /> Mark Attendance
                </h2>
                <div className="space-y-2">
                  {attendance.map((a: any) => (
                    <div key={a.volunteer_id} className="flex items-center justify-between py-2 border-b border-gray-100 last:border-0">
                      <p className="text-sm font-medium">{a.name || a.volunteer_id}</p>
                      <div className="flex gap-2">
                        <button
                          onClick={() => markMutation.mutate({ problem_id: selectedProblem, volunteer_id: a.volunteer_id, present: true })}
                          className={`text-xs py-1 px-3 rounded-lg ${a.present === true ? 'bg-green-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-green-100'}`}
                        >Present</button>
                        <button
                          onClick={() => markMutation.mutate({ problem_id: selectedProblem, volunteer_id: a.volunteer_id, present: false })}
                          className={`text-xs py-1 px-3 rounded-lg ${a.present === false ? 'bg-red-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-red-100'}`}
                        >Absent</button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {selectedProblem && attendance.length === 0 && (
              <div className="card text-center py-8 text-gray-500">No volunteers assigned to this problem yet</div>
            )}
          </div>
        )}

        {tab === 'report_problem' && (
          <div className="card max-w-lg">
            <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <Plus size={18} /> Report New Problem
            </h2>
            <form
              onSubmit={(e) => { e.preventDefault(); reportMutation.mutate({ ...newReport, source: 'form' }) }}
              className="space-y-4"
            >
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Title</label>
                <input
                  required value={newReport.title}
                  onChange={(e) => setNewReport({ ...newReport, title: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  required rows={4} value={newReport.description}
                  onChange={(e) => setNewReport({ ...newReport, description: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  placeholder="Describe what you observed on the ground"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Urgency</label>
                <select
                  value={newReport.urgency}
                  onChange={(e) => setNewReport({ ...newReport, urgency: e.target.value })}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  {['low', 'medium', 'high', 'critical'].map((u) => (
                    <option key={u} value={u}>{u}</option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Lat</label>
                  <input type="number" step="0.0001" value={newReport.lat}
                    onChange={(e) => setNewReport({ ...newReport, lat: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Lng</label>
                  <input type="number" step="0.0001" value={newReport.lng}
                    onChange={(e) => setNewReport({ ...newReport, lng: parseFloat(e.target.value) })}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2" />
                </div>
              </div>
              <button type="submit" disabled={reportMutation.isPending} className="btn-primary w-full">
                {reportMutation.isPending ? 'Submitting...' : 'Submit Report'}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  )
}

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { leaderboardApi } from '../services/api'
import Navbar from '../components/Navbar'
import { Trophy, Users, Building2 } from 'lucide-react'

type Board = 'volunteers' | 'ngos'

const medalColors = ['text-yellow-500', 'text-gray-400', 'text-amber-600']
const badgeClass: Record<string, string> = {
  Platinum: 'badge-platinum',
  Gold: 'badge-gold',
  Silver: 'badge-silver',
  Bronze: 'badge-bronze',
}

export default function LeaderboardPage() {
  const [board, setBoard] = useState<Board>('volunteers')

  const { data: volunteers = [], isLoading: vLoading } = useQuery({
    queryKey: ['lb-volunteers'],
    queryFn: () => leaderboardApi.volunteers(),
    enabled: board === 'volunteers',
  })

  const { data: ngos = [], isLoading: nLoading } = useQuery({
    queryKey: ['lb-ngos'],
    queryFn: () => leaderboardApi.ngos(),
    enabled: board === 'ngos',
  })

  const data = board === 'volunteers' ? volunteers : ngos
  const loading = board === 'volunteers' ? vLoading : nLoading

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="max-w-3xl mx-auto p-6">
        <h1 className="text-2xl font-bold text-gray-900 mb-6 flex items-center gap-2">
          <Trophy size={24} className="text-yellow-500" /> Leaderboard
        </h1>

        <div className="flex gap-2 mb-6 p-1 bg-gray-100 rounded-lg w-fit">
          <button
            onClick={() => setBoard('volunteers')}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${board === 'volunteers' ? 'bg-white shadow text-gray-900' : 'text-gray-600 hover:text-gray-900'}`}
          >
            <Users size={16} /> Volunteers
          </button>
          <button
            onClick={() => setBoard('ngos')}
            className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${board === 'ngos' ? 'bg-white shadow text-gray-900' : 'text-gray-600 hover:text-gray-900'}`}
          >
            <Building2 size={16} /> NGOs
          </button>
        </div>

        {loading ? (
          <div className="text-center py-10 text-gray-400">Loading...</div>
        ) : (
          <div className="space-y-2">
            {data.map((entry: any, i: number) => (
              <div
                key={entry.id}
                className={`card flex items-center gap-4 ${i < 3 ? 'border-2 border-opacity-30' : ''} ${i === 0 ? 'border-yellow-400' : i === 1 ? 'border-gray-400' : i === 2 ? 'border-amber-500' : ''}`}
              >
                <div className={`text-xl font-bold w-8 text-center ${medalColors[i] || 'text-gray-400'}`}>
                  {i < 3 ? ['🥇', '🥈', '🥉'][i] : `#${entry.rank}`}
                </div>
                <div className="flex-1">
                  <p className="font-medium text-gray-900">{entry.name}</p>
                  {board === 'volunteers' && (
                    <p className="text-xs text-gray-500">
                      Tasks: {entry.tasks_completed || 0} •
                      Hours: {entry.hours_total || 0} •
                      Reliability: {Math.round((entry.reliability || 0) * 100)}%
                    </p>
                  )}
                  {board === 'ngos' && (
                    <p className="text-xs text-gray-500">
                      Problems resolved: {entry.problems_resolved || 0} •
                      Rating: {entry.rating || 0}
                    </p>
                  )}
                </div>
                {entry.badge && (
                  <span className={badgeClass[entry.badge] || 'badge-bronze'}>
                    {entry.badge}
                  </span>
                )}
                {entry.score !== undefined && (
                  <div className="text-right">
                    <p className="font-bold text-gray-900">{Math.round(entry.score || 0)}</p>
                    <p className="text-xs text-gray-400">pts</p>
                  </div>
                )}
              </div>
            ))}
            {data.length === 0 && (
              <div className="card text-center py-10 text-gray-500">
                No data yet. Check back after volunteers complete tasks!
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

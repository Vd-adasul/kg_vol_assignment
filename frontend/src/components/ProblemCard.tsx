import { MapPin, Users, Clock } from 'lucide-react'
import { Problem } from '../types'
import { Link } from 'react-router-dom'

interface Props {
  problem: Problem
  onUpvote?: (id: string) => void
  onApply?: (id: string) => void
  showApply?: boolean
}

const urgencyClass: Record<string, string> = {
  low: 'urgency-low',
  medium: 'urgency-medium',
  high: 'urgency-high',
  critical: 'urgency-critical',
}

export default function ProblemCard({ problem, onUpvote, onApply, showApply }: Props) {
  return (
    <div className="card hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-2">
        <Link to={`/problems/${problem.id}`} className="font-semibold text-gray-900 hover:text-blue-600">
          {problem.title}
        </Link>
        <span className={urgencyClass[problem.urgency] || 'urgency-medium'}>
          {problem.urgency}
        </span>
      </div>

      <p className="text-sm text-gray-600 mb-3 line-clamp-2">{problem.description}</p>

      <div className="flex flex-wrap gap-1 mb-3">
        {(problem.skills_needed || []).slice(0, 3).map((s) => (
          <span key={s} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">{s}</span>
        ))}
      </div>

      <div className="flex items-center gap-4 text-xs text-gray-500">
        <span className="flex items-center gap-1">
          <Users size={12} /> {problem.slots_open} slots
        </span>
        <span className="flex items-center gap-1">
          <MapPin size={12} /> {problem.category}
        </span>
        <span className="bg-gray-100 px-2 py-0.5 rounded-full">{problem.status}</span>
      </div>

      <div className="flex gap-2 mt-3">
        {onUpvote && (
          <button
            onClick={() => onUpvote(problem.id)}
            className="text-xs btn-secondary py-1 px-3"
          >
            ▲ {problem.upvote_count ?? 0}
          </button>
        )}
        {showApply && onApply && (
          <button
            onClick={() => onApply(problem.id)}
            className="text-xs btn-primary py-1 px-3"
          >
            Apply
          </button>
        )}
      </div>
    </div>
  )
}

import type { HistorySession } from '../../types'
import { relativeTime, truncate } from '../../lib/utils'

interface Props {
  sessions: HistorySession[]
  activeSessionId: string
  onSelect: (sessionId: string) => void
}

const SUMMARY_MAX = 20

export default function ThreadList({ sessions, activeSessionId, onSelect }: Props) {
  if (sessions.length === 0) {
    return (
      <p className="text-xs text-neutral-600 px-3 py-4">No history yet.</p>
    )
  }

  return (
    <ul className="flex-1 overflow-y-auto">
      {sessions.map((s) => {
        const isActive = s.session_id === activeSessionId
        return (
          <li key={s.session_id}>
            <button
              onClick={() => onSelect(s.session_id)}
              className={`w-full text-left px-3 py-2 flex flex-col gap-0.5 transition-colors ${
                isActive
                  ? 'bg-neutral-700 text-neutral-100'
                  : 'text-neutral-400 hover:bg-neutral-800 hover:text-neutral-200'
              }`}
            >
              <span className="text-sm font-medium leading-tight truncate">
                {truncate(s.summary, SUMMARY_MAX)}
              </span>
              <span className="text-xs text-neutral-600">
                {relativeTime(s.updated_at)}
              </span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}

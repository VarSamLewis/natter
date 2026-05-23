import type { AppView, HistorySession, UserModel } from '../../types'
import ThreadList from './ThreadList'
import ModelSelector from './ModelSelector'

interface Props {
  sessions: HistorySession[]
  userModels: UserModel[]
  activeModel: string
  activeSessionId: string
  activeView: AppView
  username: string
  onNewChat: () => void
  onSelectSession: (id: string) => void
  onModelChange: (id: string) => void
  onViewChange: (view: AppView) => void
  onLogout: () => void
}

function NavIcon({ label, active, onClick, children }: {
  label: string
  active: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      title={label}
      aria-label={label}
      onClick={onClick}
      className={`p-2 rounded transition-colors ${
        active
          ? 'text-neutral-100 bg-neutral-700'
          : 'text-neutral-500 hover:text-neutral-200 hover:bg-neutral-800'
      }`}
    >
      {children}
    </button>
  )
}

export default function Sidebar({
  sessions, userModels, activeModel, activeSessionId,
  activeView, username, onNewChat, onSelectSession, onModelChange, onViewChange, onLogout,
}: Props) {
  return (
    <aside className="flex flex-col w-[16%] min-w-[11rem] max-w-xs h-full bg-neutral-900 border-r border-neutral-800 shrink-0">
      <div className="flex items-center justify-between px-3 pt-3 pb-2">
        <span className="text-sm font-semibold text-neutral-300 tracking-wide">Natter</span>
        <button
          onClick={onNewChat}
          title="New chat"
          className="text-xs px-2 py-1 rounded bg-neutral-700 hover:bg-neutral-600 text-neutral-200 transition-colors"
        >
          + New
        </button>
      </div>

      <div className="flex-1 overflow-hidden flex flex-col">
        <ThreadList
          sessions={sessions}
          activeSessionId={activeSessionId}
          onSelect={onSelectSession}
        />
      </div>

      <div className="border-t border-neutral-800 pt-2">
        <ModelSelector models={userModels} activeModel={activeModel} onChange={onModelChange} />
        <div className="flex items-center justify-between px-2 pb-3">
          <div className="flex items-center gap-1">
            <NavIcon label="Chat" active={activeView === 'chat'} onClick={() => onViewChange('chat')}>
              <svg width="1.1em" height="1.1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
              </svg>
            </NavIcon>
            <NavIcon label="Settings" active={activeView === 'settings'} onClick={() => onViewChange('settings')}>
              <svg width="1.1em" height="1.1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
              </svg>
            </NavIcon>
            <NavIcon label="Diagnostics" active={activeView === 'diagnostics'} onClick={() => onViewChange('diagnostics')}>
              <svg width="1.1em" height="1.1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
              </svg>
            </NavIcon>
          </div>
          <button
            title={`Sign out (${username})`}
            onClick={onLogout}
            className="p-2 rounded text-neutral-600 hover:text-neutral-300 hover:bg-neutral-800 transition-colors"
          >
            <svg width="1.1em" height="1.1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>
            </svg>
          </button>
        </div>
      </div>
    </aside>
  )
}

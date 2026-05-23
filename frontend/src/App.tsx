import { useCallback, useEffect, useRef, useState } from 'react'
import type { AppView, ChatMessage, HistorySession, Settings, UserModel } from './types'
import { fetchHistory, fetchSession, fetchUserModels, logout, streamChat } from './lib/api'
import { clearToken, getToken, getUsername, saveSessionId, saveSettings } from './lib/storage'
import { newUuid } from './lib/utils'
import LoginView from './components/auth/LoginView'
import Sidebar from './components/sidebar/Sidebar'
import ChatView from './components/chat/ChatView'
import SettingsView from './components/settings/SettingsView'
import DiagnosticsView from './components/diagnostics/DiagnosticsView'

const initial = window.__INITIAL_STATE__

export default function App() {
  const [token, setToken] = useState<string>(() => getToken())
  const [username, setUsername] = useState<string>(() => getUsername())

  const [view, setView] = useState<AppView>('chat')
  const [settings, setSettings] = useState<Settings>({
    backendUrl: initial.backendUrl,
    activeModel: initial.activeModel,
  })
  const [userModels, setUserModels] = useState<UserModel[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [sessions, setSessions] = useState<HistorySession[]>([])
  const [activeSessionId, setActiveSessionId] = useState<string>(
    initial.activeSessionId || newUuid(),
  )
  const [isStreaming, setIsStreaming] = useState(false)
  const streamingMsgIndex = useRef<number>(-1)

  const isLoggedIn = Boolean(token)

  useEffect(() => {
    if (!isLoggedIn) return
    fetchUserModels(token).then((models) => {
      setUserModels(models)
      if (!settings.activeModel && models.length > 0) {
        setSettings((prev) => {
          const next = { ...prev, activeModel: models[0].model_identifier }
          saveSettings(next)
          return next
        })
      }
    }).catch(() => {})
    fetchHistory(settings.backendUrl, token).then(setSessions).catch(() => {})
    saveSessionId(activeSessionId)
  }, [isLoggedIn, token]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleLogin = useCallback((newToken: string, newUsername: string) => {
    setToken(newToken)
    setUsername(newUsername)
  }, [])

  const handleLogout = useCallback(async () => {
    await logout(settings.backendUrl, token)
    clearToken()
    setToken('')
    setUsername('')
    setMessages([])
    setSessions([])
    setUserModels([])
  }, [settings.backendUrl, token])

  const handleSaveSettings = useCallback((next: Settings) => {
    setSettings(next)
    saveSettings(next)
  }, [])

  const handleNewChat = useCallback(() => {
    const id = newUuid()
    setActiveSessionId(id)
    saveSessionId(id)
    setMessages([])
  }, [])

  const handleSelectSession = useCallback(async (sessionId: string) => {
    try {
      const detail = await fetchSession(settings.backendUrl, token, sessionId)
      setActiveSessionId(sessionId)
      saveSessionId(sessionId)
      setMessages(
        detail.messages.map((m) => ({ role: m.role as ChatMessage['role'], content: m.content })),
      )
      setView('chat')
    } catch {
      // silently ignore
    }
  }, [settings.backendUrl, token])

  const handleSend = useCallback(async (content: string) => {
    if (isStreaming || !content.trim()) return

    const userMsg: ChatMessage = { role: 'user', content }
    const assistantMsg: ChatMessage = { role: 'assistant', content: '' }

    setMessages((prev) => {
      const next = [...prev, userMsg, assistantMsg]
      streamingMsgIndex.current = next.length - 1
      return next
    })
    setIsStreaming(true)

    await streamChat(
      settings.backendUrl,
      token,
      settings.activeModel,
      0.7,
      [...messages, userMsg],
      activeSessionId,
      (tok) => {
        setMessages((prev) => {
          const next = [...prev]
          const idx = streamingMsgIndex.current
          if (idx >= 0) next[idx] = { ...next[idx], content: next[idx].content + tok }
          return next
        })
      },
      () => {
        setIsStreaming(false)
        fetchHistory(settings.backendUrl, token).then(setSessions).catch(() => {})
      },
      (err) => {
        setMessages((prev) => {
          const next = [...prev]
          const idx = streamingMsgIndex.current
          if (idx >= 0) next[idx] = { ...next[idx], content: `Error: ${err}` }
          return next
        })
        setIsStreaming(false)
      },
    )
  }, [isStreaming, messages, settings, activeSessionId, token])

  if (!isLoggedIn) {
    return <LoginView backendUrl={settings.backendUrl} onLogin={handleLogin} />
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-neutral-950 text-neutral-200">
      <Sidebar
        sessions={sessions}
        userModels={userModels}
        activeModel={settings.activeModel}
        activeSessionId={activeSessionId}
        activeView={view}
        username={username}
        onNewChat={handleNewChat}
        onSelectSession={handleSelectSession}
        onModelChange={(m) => handleSaveSettings({ ...settings, activeModel: m })}
        onViewChange={setView}
        onLogout={handleLogout}
      />
      <main className="flex flex-col flex-1 min-w-0">
        {view === 'chat' && (
          <ChatView messages={messages} isStreaming={isStreaming} onSend={handleSend} />
        )}
        {view === 'settings' && (
          <SettingsView
            token={token}
            userModels={userModels}
            onModelsChange={setUserModels}
          />
        )}
        {view === 'diagnostics' && (
          <DiagnosticsView backendUrl={settings.backendUrl} />
        )}
      </main>
    </div>
  )
}

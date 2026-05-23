import type { ChatMessage, HistorySession, SessionDetail, UserModel } from '../types'

type OnToken = (token: string) => void
type OnDone = () => void
type OnError = (msg: string) => void

// ---------------------------------------------------------------------------
// URL helper — always relative so Vite proxy handles routing in dev
// ---------------------------------------------------------------------------

function url(_backendUrl: string, path: string): string {
  return path
}

// ---------------------------------------------------------------------------
// Auth header helper
// ---------------------------------------------------------------------------

function authHeaders(token: string, extra: Record<string, string> = {}): Record<string, string> {
  return { Authorization: `Bearer ${token}`, ...extra }
}

// ---------------------------------------------------------------------------
// Auth
// ---------------------------------------------------------------------------

export async function login(
  backendUrl: string,
  username: string,
  password: string,
): Promise<{ access_token: string; username: string }> {
  const res = await fetch(url(backendUrl, '/api/v1/auth/login'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({})) as { detail?: string }
    throw new Error(data.detail ?? `Login failed: ${res.status}`)
  }
  return res.json() as Promise<{ access_token: string; username: string }>
}

export async function logout(backendUrl: string, token: string): Promise<void> {
  await fetch(url(backendUrl, '/api/v1/auth/logout'), {
    method: 'POST',
    headers: authHeaders(token),
  }).catch(() => {})
}

// ---------------------------------------------------------------------------
// Chat stream
// ---------------------------------------------------------------------------

export async function streamChat(
  backendUrl: string,
  token: string,
  model: string,
  temperature: number,
  messages: ChatMessage[],
  sessionId: string,
  onToken: OnToken,
  onDone: OnDone,
  onError: OnError,
): Promise<void> {
  const headers = authHeaders(token, { 'Content-Type': 'application/json' })

  let response: Response
  try {
    response = await fetch(url(backendUrl, '/api/v1/chat/stream'), {
      method: 'POST',
      headers,
      body: JSON.stringify({ model, temperature, messages, session_id: sessionId }),
    })
  } catch (err) {
    onError(`Network error: ${String(err)}`)
    return
  }

  if (response.status === 401) { onError('Session expired. Please log in again.'); return }
  if (!response.ok || !response.body) { onError(`Server error: ${response.status}`); return }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() ?? ''
      for (const line of lines) {
        const trimmed = line.trim()
        if (!trimmed.startsWith('data:')) continue
        const raw = trimmed.slice(5).trim()
        if (raw === '[DONE]') { onDone(); return }
        try {
          const parsed = JSON.parse(raw) as { token?: string; error?: string }
          if (parsed.error) { onError(parsed.error); return }
          if (parsed.token) onToken(parsed.token)
        } catch { /* malformed line — skip */ }
      }
    }
  } catch (err) {
    onError(`Stream error: ${String(err)}`)
  } finally {
    reader.releaseLock()
    onDone()
  }
}

// ---------------------------------------------------------------------------
// History
// ---------------------------------------------------------------------------

export async function fetchHistory(backendUrl: string, token: string): Promise<HistorySession[]> {
  const res = await fetch(url(backendUrl, '/api/v1/history'), { headers: authHeaders(token) })
  if (!res.ok) throw new Error(`History fetch failed: ${res.status}`)
  const data = await res.json() as { sessions: HistorySession[] }
  return data.sessions
}

export async function fetchSession(
  backendUrl: string,
  token: string,
  sessionId: string,
): Promise<SessionDetail> {
  const res = await fetch(url(backendUrl, `/api/v1/history/${sessionId}`), {
    headers: authHeaders(token),
  })
  if (!res.ok) throw new Error(`Session fetch failed: ${res.status}`)
  return res.json() as Promise<SessionDetail>
}

// ---------------------------------------------------------------------------
// User models
// ---------------------------------------------------------------------------

export async function fetchUserModels(token: string): Promise<UserModel[]> {
  const res = await fetch('/api/v1/models/saved', { headers: authHeaders(token) })
  if (!res.ok) throw new Error(`Fetch models failed: ${res.status}`)
  const data = await res.json() as { models: UserModel[] }
  return data.models
}

export async function addUserModel(
  token: string,
  payload: { provider: string; model_name: string; model_identifier: string; api_key: string },
): Promise<UserModel> {
  const res = await fetch('/api/v1/models/saved', {
    method: 'POST',
    headers: authHeaders(token, { 'Content-Type': 'application/json' }),
    body: JSON.stringify(payload),
  })
  if (res.status === 409) throw new Error('That model is already saved.')
  if (!res.ok) throw new Error(`Add model failed: ${res.status}`)
  return res.json() as Promise<UserModel>
}

export async function deleteUserModel(token: string, modelId: number): Promise<void> {
  const res = await fetch(`/api/v1/models/saved/${modelId}`, {
    method: 'DELETE',
    headers: authHeaders(token),
  })
  if (!res.ok) throw new Error(`Delete model failed: ${res.status}`)
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------

export async function pingHealth(backendUrl: string): Promise<boolean> {
  try {
    const res = await fetch(url(backendUrl, '/health'))
    return res.ok
  } catch {
    return false
  }
}

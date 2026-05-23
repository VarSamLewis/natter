import { useState } from 'react'
import { login } from '../../lib/api'
import { saveToken } from '../../lib/storage'
import Spinner from '../ui/Spinner'

interface Props {
  backendUrl: string
  onLogin: (token: string, username: string) => void
}

export default function LoginView({ backendUrl, onLogin }: Props) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username.trim() || !password) return
    setLoading(true)
    setError('')
    try {
      const data = await login(backendUrl, username.trim(), password)
      saveToken(data.access_token, data.username)
      onLogin(data.access_token, data.username)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-screen w-screen items-center justify-center bg-neutral-950">
      <div className="w-full max-w-sm px-[5%]">
        <h1 className="text-lg font-semibold text-neutral-200 mb-1">Natter</h1>
        <p className="text-sm text-neutral-500 mb-8">Sign in to continue</p>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="username" className="text-xs text-neutral-500 font-medium">
              Username
            </label>
            <input
              id="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              autoFocus
              className={inputCls}
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <label htmlFor="password" className="text-xs text-neutral-500 font-medium">
              Password
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className={inputCls}
            />
          </div>

          {error && (
            <p className="text-xs text-red-400 bg-red-950/40 border border-red-900/50 rounded px-3 py-2">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading || !username.trim() || !password}
            className="mt-1 flex items-center justify-center gap-2 py-2.5 rounded bg-neutral-600 hover:bg-neutral-500 disabled:opacity-40 disabled:cursor-not-allowed text-sm text-neutral-100 transition-colors"
          >
            {loading && <Spinner />}
            {loading ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </div>
    </div>
  )
}

const inputCls =
  'w-full bg-neutral-800 border border-neutral-700 text-neutral-200 text-sm rounded px-3 py-2 focus:outline-none focus:border-neutral-500 transition-colors'

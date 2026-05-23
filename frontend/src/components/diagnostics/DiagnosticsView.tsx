import { useEffect, useState } from 'react'
import { pingHealth } from '../../lib/api'

interface Props {
  backendUrl: string
}

type HealthStatus = 'checking' | 'ok' | 'error'

export default function DiagnosticsView({ backendUrl }: Props) {
  const [health, setHealth] = useState<HealthStatus>('checking')

  useEffect(() => {
    setHealth('checking')
    pingHealth(backendUrl).then((ok) => setHealth(ok ? 'ok' : 'error'))
  }, [backendUrl])

  const recheck = () => {
    setHealth('checking')
    pingHealth(backendUrl).then((ok) => setHealth(ok ? 'ok' : 'error'))
  }

  return (
    <div className="flex-1 overflow-y-auto px-[6%] py-[4%]">
      <h1 className="text-base font-semibold text-neutral-200 mb-6">Diagnostics</h1>

      <div className="flex flex-col gap-6 max-w-lg">
        <section className="bg-neutral-900 border border-neutral-800 rounded-xl p-4 flex flex-col gap-3">
          <h2 className="text-sm font-medium text-neutral-400">Backend health</h2>
          <div className="flex items-center gap-3">
            <StatusDot status={health} />
            <span className="text-sm text-neutral-300">
              {health === 'checking' && 'Checking…'}
              {health === 'ok' && `Connected — ${backendUrl}`}
              {health === 'error' && `Unreachable — ${backendUrl}`}
            </span>
          </div>
          <button
            onClick={recheck}
            className="self-start text-xs px-3 py-1.5 rounded border border-neutral-700 hover:border-neutral-500 text-neutral-400 hover:text-neutral-200 transition-colors"
          >
            Re-check
          </button>
        </section>
      </div>
    </div>
  )
}

function StatusDot({ status }: { status: HealthStatus }) {
  const colour = status === 'ok'
    ? 'bg-emerald-500'
    : status === 'error'
    ? 'bg-red-500'
    : 'bg-yellow-500 animate-pulse'
  return <span className={`inline-block w-2 h-2 rounded-full shrink-0 ${colour}`} />
}

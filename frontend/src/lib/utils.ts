import { v4 as uuidv4 } from 'uuid'

export function newUuid(): string {
  return uuidv4()
}

export function relativeTime(isoString: string): string {
  const diff = Date.now() - new Date(isoString).getTime()
  const s = Math.floor(diff / 1000)
  if (s < 60) return 'just now'
  const m = Math.floor(s / 60)
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  const d = Math.floor(h / 24)
  if (d < 30) return `${d}d ago`
  const mo = Math.floor(d / 30)
  if (mo < 12) return `${mo}mo ago`
  return `${Math.floor(mo / 12)}y ago`
}

export function truncate(str: string, max: number): string {
  if (!str) return 'New conversation'
  return str.length <= max ? str : str.slice(0, max).trimEnd() + '…'
}

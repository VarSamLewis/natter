import type { Settings } from '../types'

const KEYS = {
  BACKEND_URL: 'nr_backend_url',
  MODEL: 'nr_model',
  SESSION_ID: 'nr_session_id',
  TOKEN: 'nr_token',
  USERNAME: 'nr_username',
} as const

export function getSettings(): Settings {
  return {
    backendUrl: localStorage.getItem(KEYS.BACKEND_URL) ?? 'http://localhost:8000',
    activeModel: localStorage.getItem(KEYS.MODEL) ?? '',
  }
}

export function saveSettings(settings: Settings): void {
  localStorage.setItem(KEYS.BACKEND_URL, settings.backendUrl)
  localStorage.setItem(KEYS.MODEL, settings.activeModel)
}

export function clearSettings(): void {
  Object.values(KEYS).forEach((k) => localStorage.removeItem(k))
}

export function getSessionId(): string {
  return localStorage.getItem(KEYS.SESSION_ID) ?? ''
}

export function saveSessionId(id: string): void {
  localStorage.setItem(KEYS.SESSION_ID, id)
}

export function getToken(): string {
  return localStorage.getItem(KEYS.TOKEN) ?? ''
}

export function saveToken(token: string, username: string): void {
  localStorage.setItem(KEYS.TOKEN, token)
  localStorage.setItem(KEYS.USERNAME, username)
}

export function clearToken(): void {
  localStorage.removeItem(KEYS.TOKEN)
  localStorage.removeItem(KEYS.USERNAME)
}

export function getUsername(): string {
  return localStorage.getItem(KEYS.USERNAME) ?? ''
}

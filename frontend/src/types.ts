export type AppView = 'chat' | 'settings' | 'diagnostics'

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant'
  content: string
}

export interface UserModel {
  id: number
  user_id: string
  provider: string
  model_name: string
  model_identifier: string
  has_key: boolean
  created_at: string
  updated_at: string
}

export interface HistorySession {
  session_id: string
  user_id: string
  summary: string
  model: string
  created_at: string
  updated_at: string
}

export interface SessionDetail {
  session_id: string
  user_id: string
  summary: string
  messages: SessionMessage[]
}

export interface SessionMessage {
  id: number
  role: string
  content: string
  sequence: number
  model: string
  created_at: string
}

export interface Settings {
  backendUrl: string
  activeModel: string
}

export interface InitialState extends Settings {
  activeSessionId: string
}

declare global {
  interface Window {
    __INITIAL_STATE__: InitialState
  }
}

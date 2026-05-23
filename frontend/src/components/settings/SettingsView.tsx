import { useState } from 'react'
import type { UserModel } from '../../types'
import { addUserModel, deleteUserModel } from '../../lib/api'
import Spinner from '../ui/Spinner'

interface Props {
  token: string
  userModels: UserModel[]
  onModelsChange: (models: UserModel[]) => void
}

const PROVIDERS = [
  { value: 'gemini',     label: 'Gemini'     },
  { value: 'openai',     label: 'OpenAI'     },
  { value: 'openrouter', label: 'OpenRouter' },
  { value: 'local',      label: 'Local (Ollama)' },
]

const MODEL_PRESETS: Record<string, { name: string; identifier: string }[]> = {
  gemini: [
    { name: 'Gemini 2.0 Flash',        identifier: 'gemini-2.0-flash' },
    { name: 'Gemini 2.0 Flash Lite',   identifier: 'gemini-2.0-flash-lite' },
    { name: 'Gemini 2.0 Pro',          identifier: 'gemini-2.0-pro' },
    { name: 'Gemini 1.5 Flash',        identifier: 'gemini-1.5-flash' },
    { name: 'Gemini 1.5 Pro',          identifier: 'gemini-1.5-pro' },
  ],
  openai: [
    { name: 'GPT-4o',                  identifier: 'gpt-4o' },
    { name: 'GPT-4o mini',             identifier: 'gpt-4o-mini' },
    { name: 'GPT-4 Turbo',             identifier: 'gpt-4-turbo' },
    { name: 'GPT-3.5 Turbo',           identifier: 'gpt-3.5-turbo' },
  ],
  openrouter: [
    { name: 'DeepSeek V3',             identifier: 'deepseek/deepseek-chat' },
    { name: 'Claude 3.5 Sonnet',       identifier: 'anthropic/claude-3.5-sonnet' },
    { name: 'Llama 3 70B',             identifier: 'meta-llama/llama-3-70b-instruct' },
    { name: 'Mistral 7B',              identifier: 'mistralai/mistral-7b-instruct' },
  ],
  local: [
    { name: 'Llama 3.2',               identifier: 'llama3.2' },
    { name: 'Mistral',                 identifier: 'mistral' },
    { name: 'Phi-3',                   identifier: 'phi3' },
    { name: 'Qwen 2.5',                identifier: 'qwen2.5' },
  ],
}

const blank = { provider: 'gemini', model_name: MODEL_PRESETS.gemini[0].name, model_identifier: MODEL_PRESETS.gemini[0].identifier, api_key: '' }

export default function SettingsView({ token, userModels, onModelsChange }: Props) {
  const [form, setForm] = useState(blank)
  const [adding, setAdding] = useState(false)
  const [addError, setAddError] = useState('')
  const [deletingId, setDeletingId] = useState<number | null>(null)

  const handleProviderChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const provider = e.target.value
    const preset = MODEL_PRESETS[provider][0]
    setForm(p => ({ ...p, provider, model_name: preset.name, model_identifier: preset.identifier, addError: '' }))
  }

  const handleModelChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const identifier = e.target.value
    const match = MODEL_PRESETS[form.provider].find(m => m.identifier === identifier)
    if (match) setForm(p => ({ ...p, model_name: match.name, model_identifier: match.identifier, addError: '' }))
  }

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.model_identifier) return
    setAdding(true)
    setAddError('')
    try {
      const created = await addUserModel(token, {
        provider: form.provider,
        model_name: form.model_name,
        model_identifier: form.model_identifier,
        api_key: form.api_key.trim(),
      })
      onModelsChange([...userModels, created])
      setForm(blank)
    } catch (err) {
      setAddError(err instanceof Error ? err.message : 'Failed to add model.')
    } finally {
      setAdding(false)
    }
  }

  const handleDelete = async (id: number) => {
    setDeletingId(id)
    try {
      await deleteUserModel(token, id)
      onModelsChange(userModels.filter(m => m.id !== id))
    } catch {
    } finally {
      setDeletingId(null)
    }
  }

  const needsKey = form.provider !== 'local'

  return (
    <div className="flex-1 overflow-y-auto px-[6%] py-[4%]">
      <h1 className="text-base font-semibold text-neutral-200 mb-6">Models</h1>

      {/* Saved models table */}
      <div className="mb-8">
        {userModels.length === 0 ? (
          <p className="text-sm text-neutral-600">No models added yet.</p>
        ) : (
          <div className="flex flex-col gap-1">
            {userModels.map(m => (
              <div
                key={m.id}
                className="flex items-center justify-between gap-3 bg-neutral-900 border border-neutral-800 rounded-lg px-3 py-2.5"
              >
                <div className="flex flex-col min-w-0">
                  <span className="text-sm text-neutral-200 font-medium truncate">{m.model_name}</span>
                  <span className="text-xs text-neutral-500 truncate">{m.provider}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {m.has_key && (
                    <span className="text-xs text-emerald-600">key</span>
                  )}
                  <button
                    onClick={() => handleDelete(m.id)}
                    disabled={deletingId === m.id}
                    className="p-1 rounded text-neutral-600 hover:text-red-400 hover:bg-neutral-800 transition-colors disabled:opacity-40"
                    title="Remove"
                  >
                    {deletingId === m.id ? <Spinner /> : (
                      <svg width="0.9em" height="0.9em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4h6v2"/>
                      </svg>
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Add model form */}
      <h2 className="text-sm font-medium text-neutral-400 mb-4">Add model</h2>
      <form onSubmit={handleAdd} className="flex flex-col gap-4 max-w-lg">
        <Field label="Provider" id="add-provider">
          <select
            id="add-provider"
            value={form.provider}
            onChange={handleProviderChange}
            className={inputCls}
          >
            {PROVIDERS.map(p => (
              <option key={p.value} value={p.value}>{p.label}</option>
            ))}
          </select>
        </Field>

        <Field label="Model name" id="add-model">
          <select
            id="add-model"
            value={form.model_identifier}
            onChange={handleModelChange}
            className={inputCls}
          >
            {MODEL_PRESETS[form.provider].map(m => (
              <option key={m.identifier} value={m.identifier}>{m.name}</option>
            ))}
          </select>
        </Field>

        {needsKey && (
          <Field label="API key" id="add-key">
            <input
              id="add-key"
              type="password"
              value={form.api_key}
              onChange={(e) => setForm(p => ({ ...p, api_key: e.target.value, addError: '' }))}
              placeholder="AIzaSy…"
              className={inputCls}
              autoComplete="off"
            />
          </Field>
        )}

        {addError && (
          <p className="text-xs text-red-400 bg-red-950/40 border border-red-900/50 rounded px-3 py-2">
            {addError}
          </p>
        )}

        <div>
          <button
            type="submit"
            disabled={adding || !form.model_identifier}
            className="flex items-center gap-2 px-4 py-2 text-sm rounded bg-neutral-600 hover:bg-neutral-500 disabled:opacity-40 disabled:cursor-not-allowed text-neutral-100 transition-colors"
          >
            {adding && <Spinner />}
            {adding ? 'Adding…' : 'Add model'}
          </button>
        </div>
      </form>
    </div>
  )
}

const inputCls = 'w-full bg-neutral-800 border border-neutral-700 text-neutral-200 text-sm rounded px-3 py-2 focus:outline-none focus:border-neutral-500 transition-colors'

function Field({ label, id, children }: { label: string; id: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-xs text-neutral-500 font-medium">{label}</label>
      {children}
    </div>
  )
}

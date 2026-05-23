import type { UserModel } from '../../types'

interface Props {
  models: UserModel[]
  activeModel: string
  onChange: (modelIdentifier: string) => void
}

export default function ModelSelector({ models, activeModel, onChange }: Props) {
  return (
    <div className="px-2 pb-3">
      <label className="block text-xs text-neutral-500 mb-1 px-1">Model</label>
      <select
        value={activeModel}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-neutral-800 border border-neutral-700 text-neutral-200 text-sm rounded px-2 py-1.5 focus:outline-none focus:border-neutral-500 truncate"
      >
        {models.length === 0 && (
          <option value="">No models — add in Settings</option>
        )}
        {models.map((m) => (
          <option key={m.id} value={m.model_identifier}>
            {m.model_name}
          </option>
        ))}
      </select>
    </div>
  )
}

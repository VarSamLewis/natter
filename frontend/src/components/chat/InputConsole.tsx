import { useRef, useState } from 'react'
import Spinner from '../ui/Spinner'

interface Props {
  onSend: (content: string) => void
  isStreaming: boolean
  disabled: boolean
}

export default function InputConsole({ onSend, isStreaming, disabled }: Props) {
  const [value, setValue] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const resize = () => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 200)}px`
  }

  const submit = () => {
    const trimmed = value.trim()
    if (!trimmed || isStreaming) return
    onSend(trimmed)
    setValue('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="border-t border-neutral-800 bg-neutral-950 px-[4%] py-3">
      <div className="flex items-end gap-2 bg-neutral-800 border border-neutral-700 rounded-xl px-3 py-2 focus-within:border-neutral-500 transition-colors">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(e) => { setValue(e.target.value); resize() }}
          onKeyDown={handleKeyDown}
          placeholder="Message…"
          rows={1}
          disabled={disabled || isStreaming}
          className="flex-1 bg-transparent resize-none text-sm text-neutral-100 placeholder-neutral-600 focus:outline-none leading-relaxed max-h-[12rem] overflow-y-auto"
        />
        <button
          onClick={submit}
          disabled={!value.trim() || isStreaming || disabled}
          className="shrink-0 mb-0.5 p-1.5 rounded-lg bg-neutral-600 hover:bg-neutral-500 disabled:opacity-40 disabled:cursor-not-allowed text-neutral-100 transition-colors"
          aria-label="Send"
        >
          {isStreaming ? (
            <Spinner className="w-[1em] h-[1em]" />
          ) : (
            <svg width="1em" height="1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
            </svg>
          )}
        </button>
      </div>
      <p className="text-xs text-neutral-700 mt-1.5 text-center select-none">
        Enter to send · Shift+Enter for newline
      </p>
    </div>
  )
}

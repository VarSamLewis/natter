import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import Spinner from '../ui/Spinner'
import type { ChatMessage } from '../../types'

interface Props {
  message: ChatMessage
  isStreaming: boolean
  isLast: boolean
}

export default function MessageBubble({ message, isStreaming, isLast }: Props) {
  const isUser = message.role === 'user'
  const isAssistant = message.role === 'assistant'
  const showSpinner = isAssistant && isLast && isStreaming && message.content === ''

  if (isUser) {
    return (
      <div className="flex justify-end px-[4%] py-1.5">
        <div className="max-w-[70%] bg-neutral-700 text-neutral-100 rounded-2xl rounded-tr-sm px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap break-words">
          {message.content}
        </div>
      </div>
    )
  }

  return (
    <div className="flex justify-start px-[4%] py-1.5">
      <div className="max-w-[80%] text-neutral-200 text-sm leading-relaxed">
        {showSpinner ? (
          <Spinner />
        ) : (
          <div className="prose prose-invert prose-sm max-w-none
            prose-p:my-1 prose-pre:bg-neutral-800 prose-pre:rounded prose-pre:text-xs
            prose-code:bg-neutral-800 prose-code:px-1 prose-code:rounded prose-code:text-xs
            prose-headings:text-neutral-100 prose-strong:text-neutral-100
            prose-table:text-xs prose-td:border-neutral-700 prose-th:border-neutral-700">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  )
}

import type { ChatMessage } from '../../types'
import MessageList from './MessageList'
import InputConsole from './InputConsole'

interface Props {
  messages: ChatMessage[]
  isStreaming: boolean
  onSend: (content: string) => void
}

export default function ChatView({ messages, isStreaming, onSend }: Props) {
  return (
    <div className="flex flex-col h-full">
      <MessageList messages={messages} isStreaming={isStreaming} />
      <InputConsole onSend={onSend} isStreaming={isStreaming} disabled={false} />
    </div>
  )
}

export default function Spinner({ className = '' }: { className?: string }) {
  return (
    <span
      className={`inline-block rounded-full border-2 border-neutral-600 border-t-neutral-300 animate-spin ${className}`}
      style={{ width: '1em', height: '1em' }}
      aria-label="Loading"
    />
  )
}

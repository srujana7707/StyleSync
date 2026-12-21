import { useEffect, useState } from 'react'
import { isHealthy } from './health'

export default function ConnectionStatus() {
  const [status, setStatus] = useState('Checking backend')

  useEffect(() => {
    const controller = new AbortController()
    async function check() {
      let healthy = false
      try {
        const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(5000)])
        healthy = await isHealthy(signal)
      } catch {
        // Timeouts, network failures and invalid JSON all mean health is unconfirmed.
      }
      if (!controller.signal.aborted) {
        setStatus(healthy ? 'Backend connected' : 'Backend unavailable')
      }
    }
    check()
    const timer = setInterval(check, 15000)
    return () => {
      controller.abort()
      clearInterval(timer)
    }
  }, [])

  const color = status === 'Backend connected' ? 'bg-[#357357]' : 'bg-[#ac672d]'
  return (
    <span role="status" className="flex items-center gap-2 text-sm">
      <span className={'size-2 rounded-full ' + color} />
      {status}
    </span>
  )
}

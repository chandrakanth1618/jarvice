import React, { useEffect, useRef, useState } from 'react'

function useBackend() {
  const wsRef = useRef<WebSocket | null>(null)
  const [events, setEvents] = useState<any[]>([])
  const [isRunning, setIsRunning] = useState(false)
  const [reconnectKey, setReconnectKey] = useState(0)

  useEffect(() => {
    const ws = new WebSocket('ws://127.0.0.1:8000/ws')
    wsRef.current = ws

    ws.onmessage = (ev) => {
      const data = JSON.parse(ev.data)
      setEvents((e) => [...e, data])

      // Track running state
      if (data.type === 'complete' || data.type === 'error') {
        setIsRunning(false)
      } else if (data.type === 'step') {
        setIsRunning(true)
      }
    }

    ws.onerror = () => {
      setIsRunning(false)
    }

    ws.onclose = () => {
      setIsRunning(false)
    }

    return () => {
      ws.close()
    }
  }, [reconnectKey])

  const sendGoal = (goal: string, maxSteps: number = 20) => {
    if (!wsRef.current || isRunning) return
    setIsRunning(true)
    setEvents([]) // Clear previous events
    wsRef.current.send(
      JSON.stringify({
        type: 'goal_loop',
        goal,
        max_steps: maxSteps,
      }),
    )
  }

  const stop = () => {
    // Closing the WebSocket will cause the backend goal_loop to stop on the next send
    wsRef.current?.close()
    wsRef.current = null
    setIsRunning(false)
    // Recreate a fresh connection for the next run
    setReconnectKey((k) => k + 1)
  }

  return { events, sendGoal, isRunning, stop }
}

export default function App() {
  const { events, sendGoal, isRunning, stop } = useBackend()
  const [goal, setGoal] = useState('Open Notepad and type hello')
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="fixed bottom-4 right-4">
      <div className="rounded-full w-14 h-14 bg-indigo-500 shadow-lg flex items-center justify-center cursor-pointer select-none" onClick={() => setExpanded((x) => !x)}>
        <span className="font-bold">AI</span>
      </div>
      {expanded && (
        <div className="mt-3 w-96 bg-gray-800/90 backdrop-blur rounded-lg p-3 border border-gray-700">
          <div className="flex gap-2">
            <input
              className="flex-1 bg-gray-900 border border-gray-700 rounded px-2 py-1"
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              placeholder="Describe your goal..."
              disabled={isRunning}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !isRunning) {
                  sendGoal(goal)
                }
              }}
            />
            <button
              className={`px-3 py-1 rounded ${isRunning ? 'bg-gray-600 cursor-not-allowed' : 'bg-indigo-600 hover:bg-indigo-700'
                }`}
              onClick={() => sendGoal(goal)}
              disabled={isRunning}
            >
              {isRunning ? 'Running...' : 'Run'}
            </button>
            {isRunning && (
              <button
                className="px-3 py-1 rounded bg-red-600 hover:bg-red-700"
                onClick={stop}
                type="button"
              >
                Stop
              </button>
            )}
          </div>
          {isRunning && (
            <div className="mt-2 text-xs text-yellow-400">
              ⚡ Autonomous execution in progress...
            </div>
          )}
          <div className="mt-3 h-56 overflow-auto text-sm space-y-2">
            {events.length === 0 ? (
              <div className="text-gray-500 text-center py-4">No events yet. Enter a goal and click Run.</div>
            ) : (
              events.map((e, i) => {
                if (e.type === 'step') {
                  return (
                    <div key={i} className="bg-blue-900/30 border border-blue-700 rounded p-2">
                      <div className="text-blue-300 font-semibold">Step {e.idx !== undefined ? e.idx + 1 : ''}</div>
                      <pre className="text-xs mt-1 whitespace-pre-wrap">{JSON.stringify(e.step, null, 2)}</pre>
                    </div>
                  )
                } else if (e.type === 'result') {
                  return (
                    <div key={i} className="bg-green-900/30 border border-green-700 rounded p-2">
                      <div className="text-green-300 font-semibold">Result</div>
                      <pre className="text-xs mt-1 whitespace-pre-wrap">{JSON.stringify(e.result, null, 2)}</pre>
                    </div>
                  )
                } else if (e.type === 'complete') {
                  return (
                    <div key={i} className="bg-purple-900/30 border border-purple-700 rounded p-2">
                      <div className="text-purple-300 font-semibold">✓ Complete: {e.reason}</div>
                    </div>
                  )
                } else if (e.type === 'confirm_needed') {
                  return (
                    <div key={i} className="bg-yellow-900/30 border border-yellow-700 rounded p-2">
                      <div className="text-yellow-300 font-semibold">⚠ Confirmation needed</div>
                      <pre className="text-xs mt-1 whitespace-pre-wrap">{JSON.stringify(e.step, null, 2)}</pre>
                    </div>
                  )
                } else {
                  return (
                    <pre key={i} className="bg-gray-900 border border-gray-700 rounded p-2 whitespace-pre-wrap">{JSON.stringify(e, null, 2)}</pre>
                  )
                }
              })
            )}
          </div>
        </div>
      )}
    </div>
  )
}

import { useState, useCallback, useRef } from "react"

export function useAGMStream() {
  const [events, setEvents] = useState([])     // [{node, status}]
  const [result, setResult] = useState(null)   // final_json
  const [status, setStatus] = useState("idle") // idle | streaming | done | error
  const esRef = useRef(null)

  const analyze = useCallback((ticker, year) => {
    // Close any existing connection before starting a new one
    if (esRef.current) esRef.current.close()

    setEvents([])
    setResult(null)
    setStatus("streaming")

    const es = new EventSource(`http://localhost:8000/analyze/${ticker}/${year}`)
    esRef.current = es

    es.onmessage = (e) => {
      const data = JSON.parse(e.data)

      if (data.done) {
        setStatus("done")
        es.close()
      } else if (data.final_json) {
        setResult(data.final_json)
      } else if (data.status) {
        setEvents(prev => [...prev, { node: data.node, status: data.status }])
        if (data.status.startsWith("ERROR:")) setStatus("error")
      }
    }

    es.onerror = () => {
      setStatus("error")
      es.close()
    }
  }, [])

  return { events, result, status, analyze }
}

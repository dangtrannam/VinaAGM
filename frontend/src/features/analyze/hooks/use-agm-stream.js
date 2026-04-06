import { useState, useCallback, useRef } from "react"

export function useAGMStream() {
  const [events, setEvents] = useState([])     // [{node, status, ts}]
  const [result, setResult] = useState(null)   // final_json
  const [status, setStatus] = useState("idle") // idle | streaming | done | error
  const [startTs, setStartTs] = useState(null) // ms timestamp when streaming began
  const esRef = useRef(null)

  const analyze = useCallback((ticker, year) => {
    if (esRef.current) esRef.current.close()

    setEvents([])
    setResult(null)
    setStatus("streaming")
    setStartTs(Date.now())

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
        setEvents(prev => [...prev, { node: data.node, status: data.status, ts: Date.now() }])
        if (data.status.startsWith("ERROR:")) setStatus("error")
      }
    }

    es.onerror = () => {
      setStatus("error")
      es.close()
    }
  }, [])

  return { events, result, status, startTs, analyze }
}

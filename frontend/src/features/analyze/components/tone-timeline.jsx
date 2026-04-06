import { useState, useEffect } from "react"
import { fetchToneHistory, deleteFromWatchlist } from "@/features/watchlist/hooks/use-watchlist"

export function ToneTimeline({ ticker, onClose }) {
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchToneHistory(ticker).then(data => {
      setHistory(data)
      setLoading(false)
    })
  }, [ticker])

  const handleDelete = async (year) => {
    await deleteFromWatchlist(ticker, year)
    setHistory(prev => prev.filter(r => r.year !== year))
  }

  return (
    <div className="timeline-panel">
      <div className="timeline-header">
        <h3>{ticker} — Tone History</h3>
        <button className="close-btn" onClick={onClose}>✕</button>
      </div>
      {loading ? (
        <p className="timeline-loading">Loading...</p>
      ) : history.length === 0 ? (
        <p className="timeline-loading">No saved analyses for {ticker}.</p>
      ) : (
        history.map(row => (
          <div key={row.year} className="timeline-row">
            <span className="timeline-year">{row.year}</span>
            <span className="timeline-vibe">{row.overall_vibe ?? "—"}</span>
            <button
              className="delete-btn"
              onClick={() => handleDelete(row.year)}
              title="Remove"
            >
              ✕
            </button>
          </div>
        ))
      )}
    </div>
  )
}

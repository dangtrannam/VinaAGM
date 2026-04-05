import { useState } from "react"
import { saveToWatchlist } from "../hooks/use-watchlist"
import { ToneTimeline } from "./tone-timeline"

const TONE_COLORS = {
  Confident:  "#22c55e",
  Optimistic: "#3b82f6",
  Cautious:   "#f59e0b",
  Neutral:    "#6b7280",
  Defensive:  "#f97316",
  Evasive:    "#ef4444",
}

export function ResultsDashboard({ result }) {
  const [saved, setSaved] = useState(false)
  const [showTimeline, setShowTimeline] = useState(false)

  if (!result) return null

  const handleSave = async () => {
    await saveToWatchlist(result)
    setSaved(true)
  }

  return (
    <div className="dashboard">
      <div className="vibe-header">
        <h2>{result.ticker} {result.year} AGM</h2>
        <span className="vibe-badge">{result.overall_vibe}</span>
        <div className="vibe-actions">
          <button className="save-btn" onClick={handleSave} disabled={saved}>
            {saved ? "✓ Saved" : "+ Add to Watchlist"}
          </button>
          <button className="history-btn" onClick={() => setShowTimeline(t => !t)}>
            Tone History
          </button>
        </div>
      </div>

      {showTimeline && (
        <ToneTimeline ticker={result.ticker} onClose={() => setShowTimeline(false)} />
      )}

      {result.qa_sessions.map((qa, i) => (
        <div key={i} className="qa-card">
          <p className="question"><strong>Q:</strong> {qa.question}</p>
          <p className="answer"><strong>A:</strong> {qa.answer}</p>
          <div className="qa-footer">
            <span
              className="tone-badge"
              style={{ backgroundColor: TONE_COLORS[qa.management_tone] ?? "#6b7280" }}
            >
              {qa.management_tone}
            </span>
            <span className="takeaway">{qa.takeaway}</span>
          </div>
        </div>
      ))}
    </div>
  )
}

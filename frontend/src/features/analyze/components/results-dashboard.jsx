import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { saveToWatchlist } from "@/features/watchlist/hooks/use-watchlist"
import { ToneTimeline } from "./tone-timeline"
import { getToneColor } from "@/shared/lib/tone-colors"

export function ResultsDashboard({ result }) {
  const [saved, setSaved] = useState(false)
  const [showTimeline, setShowTimeline] = useState(false)
  const navigate = useNavigate()

  if (!result) return null

  const handleSave = async () => {
    await saveToWatchlist(result)
    setSaved(true)
    // Brief delay so user sees "✓ Saved" before redirect
    setTimeout(() => navigate("/"), 800)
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
              style={{ backgroundColor: getToneColor(qa.management_tone).bg }}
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

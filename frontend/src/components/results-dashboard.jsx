const TONE_COLORS = {
  Confident:  "#22c55e",
  Optimistic: "#3b82f6",
  Cautious:   "#f59e0b",
  Neutral:    "#6b7280",
  Defensive:  "#f97316",
  Evasive:    "#ef4444",
}

export function ResultsDashboard({ result }) {
  if (!result) return null

  return (
    <div className="dashboard">
      <div className="vibe-header">
        <h2>{result.ticker} {result.year} AGM</h2>
        <span className="vibe-badge">{result.overall_vibe}</span>
      </div>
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

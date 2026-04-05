const NODE_ORDER = ["plan", "fetch", "ocr", "synthesize", "structure"]
const NODE_LABELS = {
  plan: "Search",
  fetch: "Download PDF",
  ocr: "OCR",
  synthesize: "Analyze",
  structure: "Finalize",
}

export function StreamingTerminal({ events, status }) {
  const completedNodes = new Set(events.map(e => e.node))
  // The active node is the next one after the last completed node
  const lastCompletedIndex = Math.max(...NODE_ORDER.map((n, i) => completedNodes.has(n) ? i : -1))
  const activeNode = status === "streaming" ? NODE_ORDER[lastCompletedIndex + 1] : null

  return (
    <div className="terminal">
      {NODE_ORDER.map(node => {
        const done = completedNodes.has(node)
        const active = node === activeNode
        const icon = done ? "✅" : active ? "⏳" : "⬜"
        const msg = done ? events.find(e => e.node === node)?.status : ""

        return (
          <div key={node} className="terminal-line">
            <span className="terminal-icon">{icon}</span>
            <span className="node-label">{NODE_LABELS[node]}</span>
            {msg && <span className="node-status">{msg}</span>}
          </div>
        )
      })}
      {status === "error" && (
        <div className="terminal-error">❌ {events.at(-1)?.status}</div>
      )}
    </div>
  )
}

const NODE_ORDER = ["plan", "fetch", "validate", "ocr", "validate_ocr", "synthesize", "structure"]
const NODE_LABELS = {
  plan:         "Search",
  fetch:        "Download PDF",
  validate:     "Validate PDF",
  ocr:          "OCR",
  validate_ocr: "Verify Q&A",
  synthesize:   "Analyze",
  structure:    "Finalize",
}

function Spinner() {
  return (
    <span className="inline-block w-4 h-4 rounded-full border-2 border-cyan-400 border-t-transparent animate-spin flex-shrink-0" />
  )
}

function PendingBox() {
  return <span className="inline-block w-4 h-4 rounded-sm bg-slate-700 flex-shrink-0" />
}

function formatElapsed(ms) {
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(1)}s`
}

export function StreamingTerminal({ events, status, startTs }) {
  // Aggregate per-node: last event and total completion count (for retry detection)
  const nodeData = {}
  events.forEach(e => {
    if (!nodeData[e.node]) nodeData[e.node] = { count: 0, lastEvent: null }
    nodeData[e.node].count++
    nodeData[e.node].lastEvent = e
  })

  const completedSet = new Set(Object.keys(nodeData))
  const lastCompletedIdx = Math.max(-1, ...NODE_ORDER.map((n, i) => completedSet.has(n) ? i : -1))
  const activeNode = status === "streaming" ? NODE_ORDER[lastCompletedIdx + 1] : null
  const progressPct = (completedSet.size / NODE_ORDER.length) * 100

  return (
    <div className="terminal">
      {/* Progress bar */}
      <div className="h-0.5 bg-slate-700 rounded-full mb-3">
        <div
          className="h-0.5 bg-cyan-400 rounded-full transition-all duration-500 ease-out"
          style={{ width: `${progressPct}%` }}
        />
      </div>

      {NODE_ORDER.map(node => {
        const data = nodeData[node]
        const done = !!data
        const active = node === activeNode
        const lastEvent = data?.lastEvent

        const isRetry = lastEvent?.status?.startsWith("Retry")
        const isError = lastEvent?.status?.startsWith("ERROR:")
        const elapsed = done && startTs ? formatElapsed(lastEvent.ts - startTs) : null

        const labelClass = active ? "text-cyan-400" : done ? "text-slate-300" : "text-slate-600"
        const statusClass = isError ? "text-red-400" : isRetry ? "text-amber-400" : "text-slate-400"

        return (
          <div key={node} className="terminal-line">
            {/* Icon */}
            <span className="flex items-center justify-center w-5 flex-shrink-0">
              {done  ? <span>{isError ? "❌" : "✅"}</span>
             : active ? <Spinner />
             : <PendingBox />}
            </span>

            {/* Label + retry badge */}
            <span className={`node-label ${labelClass}`}>
              {NODE_LABELS[node]}
              {data?.count > 1 && (
                <span className="ml-2 text-xs text-amber-400 font-mono">×{data.count}</span>
              )}
            </span>

            {/* Status message — animates in via CSS when first rendered */}
            {lastEvent?.status && (
              <span className={`node-status ${statusClass}`}>{lastEvent.status}</span>
            )}

            {/* Elapsed time since stream start */}
            {elapsed && (
              <span className="ml-auto text-xs text-slate-600 font-mono flex-shrink-0">{elapsed}</span>
            )}
          </div>
        )
      })}

      {status === "error" && !events.at(-1)?.status?.startsWith("ERROR:") && (
        <div className="terminal-error">❌ Connection lost</div>
      )}
    </div>
  )
}

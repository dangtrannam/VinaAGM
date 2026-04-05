// Shared tone color map — data-driven, single source of truth
export const TONE_COLORS = {
  Confident:  { bg: "#dcfce7", text: "#166534" },
  Optimistic: { bg: "#dbeafe", text: "#1e40af" },
  Cautious:   { bg: "#fef9c3", text: "#854d0e" },
  Neutral:    { bg: "#f1f5f9", text: "#475569" },
  Defensive:  { bg: "#ffedd5", text: "#9a3412" },
  Evasive:    { bg: "#fee2e2", text: "#991b1b" },
  Strategic:  { bg: "#ede9fe", text: "#5b21b6" },
}
export const DEFAULT_TONE = { bg: "#E2DDD9", text: "#374151" }

/** Resolve a vibe string to a tone color, with prefix/word matching fallback. */
export function getToneColor(vibe) {
  if (!vibe) return DEFAULT_TONE
  if (TONE_COLORS[vibe]) return TONE_COLORS[vibe]
  // Match on first word (e.g. "Optimistic and ambitious" → "Optimistic")
  const key = Object.keys(TONE_COLORS).find(k =>
    vibe.toLowerCase().startsWith(k.toLowerCase())
  )
  return key ? TONE_COLORS[key] : DEFAULT_TONE
}

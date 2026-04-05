import { useState } from "react"
import { useNavigate } from "react-router-dom"
import { fetchToneHistory, deleteFromWatchlist } from "../hooks/use-watchlist"
import { getToneColor } from "../lib/tone-colors"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { TableCell, TableRow } from "@/components/ui/table"

// Note: Collapsible skipped — DOM nesting (div inside tbody) is invalid HTML.
// Using manual open state instead, as per plan risk mitigation.

export function TickerHistoryRow({ entry, onDeleted }) {
  const [open, setOpen] = useState(false)
  const [history, setHistory] = useState(null)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const tone = getToneColor(entry.overall_vibe)

  const handleToggle = async () => {
    if (!open && !history) {
      setLoading(true)
      const data = await fetchToneHistory(entry.ticker)
      setHistory(data)
      setLoading(false)
    }
    setOpen(prev => !prev)
  }

  const handleDelete = async (year) => {
    await deleteFromWatchlist(entry.ticker, year)
    const updated = (history ?? []).filter(r => r.year !== year)
    setHistory(updated)
    if (updated.length === 0) onDeleted(entry.ticker)
  }

  return (
    <>
      {/* Summary row */}
      <TableRow className="cursor-pointer" onClick={handleToggle}>
        <TableCell className="font-semibold text-foreground w-24">{entry.ticker}</TableCell>
        <TableCell>
          <Badge style={{ backgroundColor: tone.bg, color: tone.text, border: "none" }}
            className="text-xs font-medium">
            {entry.overall_vibe ?? "—"}
          </Badge>
        </TableCell>
        <TableCell className="text-muted-foreground text-sm">{entry.latest_year}</TableCell>
        <TableCell className="text-right">
          <Button variant="ghost" size="sm" className="text-primary text-xs"
            onClick={e => { e.stopPropagation(); navigate(`/analyze?ticker=${entry.ticker}`) }}>
            Analyze →
          </Button>
        </TableCell>
      </TableRow>

      {/* Expanded history rows */}
      {open && (
        loading
          ? <TableRow>
              <TableCell colSpan={4} className="pl-8 py-2">
                <Skeleton className="h-4 w-32" />
              </TableCell>
            </TableRow>
          : (history ?? []).map(row => (
              <HistoryYearRow key={row.year} row={row} onDelete={handleDelete} />
            ))
      )}
    </>
  )
}

function HistoryYearRow({ row, onDelete }) {
  const tone = getToneColor(row.overall_vibe)
  return (
    <TableRow className="bg-muted/40">
      <TableCell className="pl-8 text-muted-foreground text-sm">{row.year}</TableCell>
      <TableCell>
        <Badge style={{ backgroundColor: tone.bg, color: tone.text, border: "none" }}
          className="text-xs font-medium">
          {row.overall_vibe ?? "—"}
        </Badge>
      </TableCell>
      <TableCell />
      <TableCell className="text-right">
        <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive text-xs"
          onClick={() => onDelete(row.year)}>
          Remove
        </Button>
      </TableCell>
    </TableRow>
  )
}

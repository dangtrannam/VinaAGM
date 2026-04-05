import { useState, useEffect } from "react"
import { Link } from "react-router-dom"
import { fetchAllWatchlist } from "../hooks/use-watchlist"
import { TickerHistoryRow } from "./ticker-history-row"
import { Skeleton } from "@/components/ui/skeleton"
import { Table, TableBody, TableHead, TableHeader, TableRow } from "@/components/ui/table"

export function WatchlistTable() {
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchAllWatchlist().then(data => {
      setEntries(data)
      setLoading(false)
    })
  }, [])

  const handleDeleted = (ticker) => {
    setEntries(prev => prev.filter(e => e.ticker !== ticker))
  }

  if (loading) {
    return (
      <div className="flex flex-col gap-3 py-4">
        {[1, 2, 3].map(i => <Skeleton key={i} className="h-12 w-full" />)}
      </div>
    )
  }

  if (entries.length === 0) {
    return (
      <div className="text-center py-16 border border-dashed border-border rounded-lg">
        <p className="text-muted-foreground mb-2">No analyses saved yet.</p>
        <p className="text-sm text-muted-foreground">
          Go to <Link to="/analyze" className="text-primary underline">Analyze</Link> to get started.
        </p>
      </div>
    )
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="w-24">Ticker</TableHead>
          <TableHead>Latest Vibe</TableHead>
          <TableHead>Year</TableHead>
          <TableHead />
        </TableRow>
      </TableHeader>
      <TableBody>
        {entries.map(entry => (
          <TickerHistoryRow key={entry.ticker} entry={entry} onDeleted={handleDeleted} />
        ))}
      </TableBody>
    </Table>
  )
}

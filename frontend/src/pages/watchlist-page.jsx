import { Link } from "react-router-dom"
import { WatchlistTable } from "../components/watchlist-table"
import { Button } from "@/components/ui/button"

export function WatchlistPage() {
  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-serif text-3xl text-foreground">My Watchlist</h1>
        <Button asChild variant="outline" size="sm">
          <Link to="/analyze">+ New Analysis</Link>
        </Button>
      </div>
      <WatchlistTable />
    </div>
  )
}

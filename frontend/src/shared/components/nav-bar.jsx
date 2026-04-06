import { Link, useLocation } from "react-router-dom"
import { cn } from "@/shared/lib/utils"

export function NavBar() {
  const { pathname } = useLocation()

  return (
    <nav className="border-b border-border bg-card">
      <div className="max-w-4xl mx-auto px-4 h-14 flex items-center justify-between">
        <Link to="/" className="font-serif text-xl font-normal text-foreground tracking-tight">
          VinaAGM
        </Link>

        <div className="flex items-center gap-1">
          <NavLink to="/" active={pathname === "/"}>Watchlist</NavLink>
          <NavLink to="/analyze" active={pathname === "/analyze"}>Analyze</NavLink>
        </div>
      </div>
    </nav>
  )
}

function NavLink({ to, active, children }) {
  return (
    <Link
      to={to}
      className={cn(
        "px-3 py-1.5 rounded text-sm font-medium transition-colors",
        active
          ? "bg-muted text-foreground"
          : "text-muted-foreground hover:text-foreground hover:bg-muted",
      )}
    >
      {children}
    </Link>
  )
}

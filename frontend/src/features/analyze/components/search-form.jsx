import { useState, useEffect } from "react"
import { useSearchParams } from "react-router-dom"

export function SearchForm({ onSubmit, disabled }) {
  const [searchParams] = useSearchParams()
  const [ticker, setTicker] = useState(searchParams.get("ticker") ?? "")
  const [year, setYear] = useState(new Date().getFullYear())

  // Sync if query param changes (e.g. navigating between tickers)
  useEffect(() => {
    const t = searchParams.get("ticker")
    if (t) setTicker(t.toUpperCase())
  }, [searchParams])

  const handleSubmit = (e) => {
    e.preventDefault()
    if (ticker.trim()) onSubmit(ticker.trim().toUpperCase(), year)
  }

  return (
    <form className="search-form" onSubmit={handleSubmit}>
      <input
        type="text"
        placeholder="Ticker (e.g. FPT)"
        value={ticker}
        onChange={e => setTicker(e.target.value)}
        disabled={disabled}
        maxLength={10}
      />
      <input
        type="number"
        value={year}
        onChange={e => setYear(Number(e.target.value))}
        disabled={disabled}
        min={2000}
        max={2099}
      />
      <button type="submit" disabled={disabled || !ticker.trim()}>
        {disabled ? "Analyzing..." : "Analyze"}
      </button>
    </form>
  )
}

const API = "http://localhost:8000/watchlist"

export async function saveToWatchlist(result) {
  await fetch(`${API}/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(result),
  })
}

export async function fetchToneHistory(ticker) {
  const res = await fetch(`${API}/${ticker}`)
  if (!res.ok) return []
  return res.json()
}

export async function fetchAllWatchlist() {
  const res = await fetch(`${API}/`)
  if (!res.ok) return []
  return res.json()
}

export async function deleteFromWatchlist(ticker, year) {
  await fetch(`${API}/${ticker}/${year}`, { method: "DELETE" })
}

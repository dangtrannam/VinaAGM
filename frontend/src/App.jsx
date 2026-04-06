import { BrowserRouter, Routes, Route } from "react-router-dom"
import { NavBar } from "./shared/components/nav-bar"
import { WatchlistPage } from "./features/watchlist"
import { AnalyzePage } from "./features/analyze"

export default function App() {
  return (
    <BrowserRouter>
      <NavBar />
      <main className="max-w-4xl mx-auto px-4 py-8">
        <Routes>
          <Route path="/" element={<WatchlistPage />} />
          <Route path="/analyze" element={<AnalyzePage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}

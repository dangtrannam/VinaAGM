import { useAGMStream } from "./hooks/use-agm-stream"
import { SearchForm } from "./components/search-form"
import { StreamingTerminal } from "./components/streaming-terminal"
import { ResultsDashboard } from "./components/results-dashboard"

export default function App() {
  const { events, result, status, analyze } = useAGMStream()

  return (
    <div className="app">
      <h1>VinaAGM</h1>
      <SearchForm onSubmit={analyze} disabled={status === "streaming"} />
      {status !== "idle" && (
        <StreamingTerminal events={events} status={status} />
      )}
      {result && <ResultsDashboard result={result} />}
    </div>
  )
}

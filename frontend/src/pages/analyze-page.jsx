import { useAGMStream } from "../hooks/use-agm-stream"
import { SearchForm } from "../components/search-form"
import { StreamingTerminal } from "../components/streaming-terminal"
import { ResultsDashboard } from "../components/results-dashboard"

export function AnalyzePage() {
  const { events, result, status, startTs, analyze } = useAGMStream()

  return (
    <div className="flex flex-col gap-6">
      <h1 className="font-serif text-3xl text-foreground">Analyze AGM</h1>
      <SearchForm onSubmit={analyze} disabled={status === "streaming"} />
      {status !== "idle" && (
        <StreamingTerminal events={events} status={status} startTs={startTs} />
      )}
      {result && <ResultsDashboard result={result} />}
    </div>
  )
}

import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from backend.agent.graph import agm_graph

router = APIRouter()

NODE_NAMES = {"plan", "fetch", "validate", "ocr", "synthesize", "structure"}


@router.get("/analyze/{ticker}/{year}")
async def analyze(ticker: str, year: int):
    return StreamingResponse(
        _stream_analysis(ticker, year),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # prevent nginx from buffering SSE
        },
    )


async def _stream_analysis(ticker: str, year: int):
    """Async generator: yields SSE-formatted strings as LangGraph nodes complete."""
    initial_state = {"ticker": ticker, "year": year}

    async for event in agm_graph.astream_events(initial_state, version="v2"):
        event_type = event.get("event", "")
        event_name = event.get("name", "")

        # Emit once per node completion — not on intermediate stream chunks
        if event_type == "on_chain_end" and event_name in NODE_NAMES:
            output = event.get("data", {}).get("output", {})
            status = output.get("status", "")

            if status:
                yield f"data: {json.dumps({'status': status, 'node': event_name})}\n\n"

            # Attach final result when structure node completes
            if event_name == "structure" and output.get("final_json"):
                yield f"data: {json.dumps({'final_json': output['final_json']})}\n\n"

    yield 'data: {"done": true}\n\n'

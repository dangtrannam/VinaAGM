from backend.agent.state import AGMState
from backend.agent.schemas import AGMOutput
from backend.logger import get_logger

log = get_logger("structure")


async def structure_node(state: AGMState) -> dict:
    """Validate and finalize the output JSON via Pydantic re-validation."""
    qa_sessions = state.get("qa_sessions") or []
    ticker = state["ticker"]
    year = state["year"]

    log.info("▶ structure | ticker=%s year=%s qa_sessions=%d", ticker, year, len(qa_sessions))

    try:
        output = AGMOutput(
            ticker=ticker,
            meeting_date=state.get("final_json", {}).get("meeting_date"),
            qa_sessions=qa_sessions,
            overall_vibe=state.get("final_json", {}).get("overall_vibe", "Unknown"),
        )
        final = output.model_dump()
        final["year"] = year
        log.info("structure | ✓ done — %d Q&A sessions, vibe='%s'", len(qa_sessions), final.get("overall_vibe"))
        return {"status": "Complete", "final_json": final}
    except Exception as e:
        log.error("structure | Pydantic validation failed: %s", e)
        return {"status": f"Structure validation failed: {e}", "final_json": None}

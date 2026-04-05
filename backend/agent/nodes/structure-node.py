from backend.agent.state import AGMState
from backend.agent.schemas import AGMOutput


async def structure_node(state: AGMState) -> dict:
    """Validate and finalize the output JSON via Pydantic re-validation."""
    qa_sessions = state.get("qa_sessions") or []
    ticker = state["ticker"]
    year = state["year"]

    try:
        output = AGMOutput(
            ticker=ticker,
            meeting_date=state.get("final_json", {}).get("meeting_date"),
            qa_sessions=qa_sessions,
            overall_vibe=state.get("final_json", {}).get("overall_vibe", "Unknown"),
        )
        final = output.model_dump()
        final["year"] = year
        return {"status": "Complete", "final_json": final}
    except Exception as e:
        return {"status": f"Structure validation failed: {e}", "final_json": None}

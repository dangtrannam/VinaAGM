from langgraph.graph import StateGraph, END
from backend.agent.state import AGMState
from backend.agent.nodes import (
    plan_node, fetch_node, validate_node,
    ocr_node, validate_ocr_node, synthesize_node, structure_node,
)

MAX_RETRIES = 2  # 3 total plan-searches: 1 original + 2 retries


def _route_after_fetch(state: AGMState) -> str:
    """Route after fetch_node.

    - pdf found          → validate (check document type)
    - page_url set       → next_fallback (try next candidate from same plan search)
    - retry budget left  → retry (fresh Gemini plan search)
    - budget exhausted   → error
    """
    if state.get("pdf_path"):
        return "proceed"
    if state.get("page_url") is not None:
        return "next_fallback"
    if (state.get("retry_count") or 0) < MAX_RETRIES:
        return "retry"
    return "error"


def _route_after_validate(state: AGMState) -> str:
    """Route after validate_node.

    - pdf_path retained  → proceed to OCR (Q&A section found)
    - page_url set       → next_fallback (try next candidate from same plan search)
    - retry budget left  → retry (fresh Gemini plan search)
    - budget exhausted   → error
    """
    if state.get("pdf_path") is not None:
        return "proceed"
    if state.get("page_url") is not None:
        return "next_fallback"
    if (state.get("retry_count") or 0) < MAX_RETRIES:
        return "retry"
    return "error"


def build_agm_graph():
    builder = StateGraph(AGMState)
    builder.add_node("plan", plan_node)
    builder.add_node("fetch", fetch_node)
    builder.add_node("validate", validate_node)
    builder.add_node("ocr", ocr_node)
    builder.add_node("validate_ocr", validate_ocr_node)
    builder.add_node("synthesize", synthesize_node)
    builder.add_node("structure", structure_node)

    builder.set_entry_point("plan")
    builder.add_edge("plan", "fetch")
    builder.add_conditional_edges(
        "fetch",
        _route_after_fetch,
        {
            "proceed":       "validate",  # PDF downloaded → check document type
            "next_fallback": "fetch",     # no PDF here → try next candidate (self-loop)
            "retry":         "plan",      # all candidates failed → fresh search
            "error":         END,
        },
    )
    builder.add_conditional_edges(
        "validate",
        _route_after_validate,
        {
            "proceed":       "ocr",    # Q&A found (or scanned PDF) → run OCR
            "next_fallback": "fetch",  # wrong doc → try next candidate
            "retry":         "plan",   # all candidates wrong → fresh search
            "error":         END,
        },
    )
    builder.add_edge("ocr", "validate_ocr")
    builder.add_conditional_edges(
        "validate_ocr",
        _route_after_validate,          # same routing logic as validate
        {
            "proceed":       "synthesize",  # Q&A confirmed in OCR text → synthesize
            "next_fallback": "fetch",       # no Q&A in OCR → try next candidate
            "retry":         "plan",        # all candidates exhausted → fresh search
            "error":         END,
        },
    )
    builder.add_edge("synthesize", "structure")
    builder.add_edge("structure", END)

    return builder.compile()


agm_graph = build_agm_graph()

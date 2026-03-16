from langgraph.graph import StateGraph, END
from backend.agent.state import AGMState
from backend.agent.nodes import plan_node
# Stub nodes — return state unchanged for now
async def fetch_node(state: AGMState) -> dict:
    return {"status": "Fetching PDF..."}

async def ocr_node(state: AGMState) -> dict:
    return {"status": "Running OCR..."}

async def synthesize_node(state: AGMState) -> dict:
    return {"status": "Synthesizing..."}

async def structure_node(state: AGMState) -> dict:
    return {"status": "Structuring output..."}

# Build graph
def build_agm_graph():
    builder = StateGraph(AGMState)
    builder.add_node("plan", plan_node)
    builder.add_node("fetch", fetch_node)
    builder.add_node("ocr", ocr_node)
    builder.add_node("synthesize", synthesize_node)
    builder.add_node("structure", structure_node)

    builder.set_entry_point("plan")
    builder.add_edge("plan", "fetch")
    builder.add_edge("fetch", "ocr")
    builder.add_edge("ocr", "synthesize")
    builder.add_edge("synthesize", "structure")
    builder.add_edge("structure", END)

    return builder.compile()

agm_graph = build_agm_graph()
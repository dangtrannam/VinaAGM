# toy_graph.py — run this standalone to understand the pattern
from typing import TypedDict
from langgraph.graph import StateGraph, END

# 1. Define state shape
class ToyState(TypedDict):
    input: str
    step_one_result: str
    final_result: str

# 2. Define nodes (plain async functions)
async def step_one(state: ToyState) -> dict:
    print(f"Step 1 received: {state['input']}")
    return {"step_one_result": state["input"].upper()}

async def step_two(state: ToyState) -> dict:
    print(f"Step 2 received: {state['step_one_result']}")
    return {"final_result": f"Done: {state['step_one_result']}"}

# 3. Build graph
builder = StateGraph(ToyState)
builder.add_node("step_one", step_one)
builder.add_node("step_two", step_two)

# 4. Wire edges
builder.set_entry_point("step_one")
builder.add_edge("step_one", "step_two")
builder.add_edge("step_two", END)

graph = builder.compile()

# 5. Run it
import asyncio
async def main():
    result = await graph.ainvoke({"input": "hello vinaagm"})
    print(result)

asyncio.run(main())
# → Step 1 received: hello vinaagm
# → Step 2 received: HELLO VINAAGM
# → {'input': 'hello vinaagm', 'step_one_result': 'HELLO VINAAGM', 'final_result': 'Done: HELLO VINAAGM'}
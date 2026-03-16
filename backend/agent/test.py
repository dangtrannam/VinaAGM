import asyncio
from backend.agent.graph import agm_graph
from backend.agent.nodes import plan_node

async def main():
    result = await plan_node({"ticker": "HPG", "year": 2025})
    print(result["page_url"])  # → some cafef.vn or hsx.vn URL
    print(result["exchange"])  # → "HSX"

if __name__ == "__main__":
    asyncio.run(main())
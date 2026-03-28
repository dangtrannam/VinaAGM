import asyncio
from backend.agent.graph import agm_graph
from backend.agent.nodes import plan_node, fetch_node

async def main():
    plan_result = await plan_node({"ticker": "FPT", "year": 2025})
    print("plan_node →", plan_result)

    if not plan_result.get("page_url"):
        print("No URL found — stopping")
        return

    fetch_result = await fetch_node({
        "ticker": "FPT", "year": 2025,
        "page_url": plan_result["page_url"],
        "fallback_urls": plan_result.get("fallback_urls", []),
    })
    print("fetch_node →", fetch_result)

if __name__ == "__main__":
    asyncio.run(main())
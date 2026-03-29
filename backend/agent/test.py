import asyncio
from backend.agent.graph import agm_graph
from backend.agent.nodes import plan_node, fetch_node, ocr_node

async def main():
    # plan_result = await plan_node({"ticker": "FPT", "year": 2025})
    # print("plan_node →", plan_result)
    #
    # if not plan_result.get("page_url"):
    #     print("No URL found — stopping")
    #     return
    #
    # fetch_result = await fetch_node({
    #     "ticker": "FPT", "year": 2025,
    #     "page_url": plan_result["page_url"],
    #     "fallback_urls": plan_result.get("fallback_urls", []),
    # })
    # print("fetch_node →", fetch_result)

    result = await ocr_node({"ticker": "FPT", "year": 2025, "pdf_path": "backend/agent/.cache/FPT_2025 - Copy_trimmed.pdf"})
    # Write to file to avoid Windows cp1252 console encoding issues with Vietnamese text
    import json
    with open("backend/agent/.cache/ocr_result.json", "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in result.items() if k != "ocr_markdown"}, f, ensure_ascii=False, indent=2)
    print("status:", result.get("status"))
    print("ocr_markdown length:", len(result.get("ocr_markdown") or ""))

if __name__ == "__main__":
    asyncio.run(main())
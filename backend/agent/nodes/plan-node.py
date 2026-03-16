from langchain_google_genai import ChatGoogleGenerativeAI
from backend.agent.state import AGMState
from backend.config import settings

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=settings.google_api_key,
).bind_tools([{"google_search": {}}])

SEARCH_PROMPT = """
You are a Vietnamese stock market research assistant.
Find the official AGM meeting minutes (Biên bản họp ĐHĐCĐ) PDF for:
  Ticker: {ticker}
  Year: {year}

Search using Vietnamese terms. The document is typically found on:
- hsx.vn or hnx.vn (official stock exchange disclosure)
- cafef.vn or vietstock.vn (financial aggregators)
- The company's official investor relations page

Return:
1. Which exchange this ticker is listed on (HSX, HNX, or UPCOM)
2. The most likely page URL where the PDF can be found
3. Up to 2 fallback URLs if available
"""

async def plan_node(state: AGMState) -> dict:
    prompt = SEARCH_PROMPT.format(ticker=state["ticker"], year=state["year"])
    response = await llm.ainvoke(prompt)

    # Extract citation URLs from grounding metadata
    urls = []
    grounding = response.response_metadata.get("grounding_metadata", {})
    for chunk in grounding.get("grounding_chunks", []):
        uri = chunk.get("web", {}).get("uri")
        if uri:
            urls.append(uri)

    return {
        "status": f"Found {len(urls)} candidate URLs for {state['ticker']} {state['year']}",
        "page_url": urls[0] if urls else None,
        "fallback_urls": urls[1:] if len(urls) > 1 else [],
        "exchange": _extract_exchange(response.content),
    }

def _extract_exchange(content: str | list) -> str:
    # content can be a list of dicts (mixed text/tool blocks) or a plain string
    if isinstance(content, list):
        text = " ".join(
            part["text"] for part in content if isinstance(part, dict) and "text" in part
        )
    else:
        text = content
    text_upper = text.upper()
    if "HNX" in text_upper:
        return "HNX"
    if "UPCOM" in text_upper:
        return "UPCOM"
    return "HSX"  # default — most large-caps are on HSX
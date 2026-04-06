import httpx
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.agent.state import AGMState
from backend.config import settings

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=settings.google_api_key,
).bind_tools([{"google_search": {}}])

SEARCH_PROMPT = """
You are a Vietnamese stock market research assistant.
Find the AGM meeting minutes PDF (Biên bản họp ĐHĐCĐ thường niên) for:
  Ticker: {ticker}
  Year: {year}

IMPORTANT — what we need:
- The actual PDF document of meeting minutes, titled "Biên bản họp Đại hội đồng cổ đông" or "Nghị quyết ĐHĐCĐ"
- A page that has a direct PDF download link for the minutes document

DO NOT return:
- vsd.vn URLs (these are record-date announcements, not meeting minutes)
- Pages about meeting date registration ("ngày đăng ký cuối cùng")
- Pages that only announce when the meeting will be held

Search with terms like: "{ticker} biên bản họp ĐHĐCĐ {year} filetype:pdf" or
"{ticker} nghị quyết đại hội cổ đông {year}"

Best sources (in order of preference):
1. hsx.vn or hnx.vn disclosure pages — official exchange filings
2. Company investor relations page (e.g., fpt.com.vn/quan-he-co-dong)
3. cafef.vn or vietstock.vn document pages that link directly to the PDF

Return:
1. Which exchange this ticker is listed on (HSX, HNX, or UPCOM)
2. The most likely page URL where the meeting minutes PDF can be downloaded
3. Up to 2 fallback URLs if available
"""

async def plan_node(state: AGMState) -> dict:
    prompt = SEARCH_PROMPT.format(ticker=state["ticker"], year=state["year"])

    # On retry: exclude URLs that have already been tried and failed
    failed = state.get("failed_urls")
    if failed:
        exclusion = "\n\nDO NOT return any of these URLs — they have already been tried and failed:\n"
        exclusion += "\n".join(f"- {u}" for u in failed)
        prompt += exclusion

    response = await llm.ainvoke(prompt)

    # Extract citation URLs from grounding metadata
    urls = []
    grounding = response.response_metadata.get("grounding_metadata", {})
    for chunk in grounding.get("grounding_chunks", []):
        uri = chunk.get("web", {}).get("uri")
        if uri:
            urls.append(uri)

    resolved = [await _resolve_redirect(u) for u in urls]
    filtered = [u for u in resolved if not _is_bad_url(u)]

    result  = {
        "status": f"Found {len(filtered)} candidate URLs for {state['ticker']} {state['year']}",
        "page_url": filtered[0] if filtered else None,
        "fallback_urls": filtered[1:] if len(filtered) > 1 else [],
        "exchange": _extract_exchange(response.content),
    }
    print(result)
    return result

# URL patterns that are announcements/record-dates, never contain meeting-minutes PDFs
_BAD_URL_PATTERNS = [
    "vsd.vn/vi/ad/",     # VSD record-date announcements
    "vsd.vn/en/ad/",
]

def _is_bad_url(url: str) -> bool:
    return any(pat in url for pat in _BAD_URL_PATTERNS)


async def _resolve_redirect(url: str) -> str:
    """Follow redirect URL and return the final destination URL."""
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10) as client:
            resp = await client.head(url)
            return str(resp.url)
    except Exception:
        return url  # fall back to original if resolution fails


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
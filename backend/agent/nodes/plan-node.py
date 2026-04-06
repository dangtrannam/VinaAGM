import httpx
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.agent.state import AGMState
from backend.config import settings
from backend.logger import get_logger

log = get_logger("plan")

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=settings.google_api_key,
).bind_tools([{"google_search": {}}])

SEARCH_PROMPT = """
You are a Vietnamese stock market research assistant.
Find the AGM meeting MINUTES PDF (Biên bản họp ĐHĐCĐ thường niên) for:
  Ticker: {ticker}
  Year: {year}

━━━ DOCUMENT TYPE — CRITICAL DISTINCTION ━━━

✅ WANT — meeting MINUTES (biên bản), which contain actual Q&A transcripts:
  • "Biên bản họp Đại hội đồng cổ đông thường niên {year}"
  • "Biên bản họp ĐHĐCĐ {year}"
  • "{ticker} AGM {year} minutes"
  • "{ticker} bien ban hop DHCD {year}"

❌ DO NOT WANT — meeting AGENDA / NOTICE (tài liệu), which list scheduled items only:
  • "Tài liệu Đại hội đồng cổ đông thường niên {year}"  ← WRONG TYPE
  • "Tài liệu họp ĐHĐCĐ {year}"                         ← WRONG TYPE
  • "Chương trình họp ĐHĐCĐ {year}"                     ← WRONG TYPE

━━━ SEARCH QUERIES TO USE ━━━

Try these queries in order:
1. "{ticker} biên bản họp ĐHĐCĐ {year} filetype:pdf"
2. "{ticker} bien ban hop DHCD {year}"
3. "{ticker} AGM {year} minutes"
4. "{ticker} nghị quyết ĐHĐCĐ {year} filetype:pdf"

━━━ SOURCES (preference order) ━━━

1. hsx.vn or hnx.vn official disclosure pages
2. Company investor relations page (e.g., fpt.com.vn/quan-he-co-dong)
3. cafef.vn or vietstock.vn document pages that link directly to the PDF

━━━ NEVER RETURN ━━━

- vsd.vn/vi/ad/ or vsd.vn/en/ad/ URLs (record-date announcements)
- Pages about "ngày đăng ký cuối cùng" (registration deadline notices)
- Any URL whose page title contains "Tài liệu đại hội" or "Chương trình họp"

━━━ RETURN ━━━

1. Which exchange this ticker is listed on (HSX, HNX, or UPCOM)
2. The most likely page URL where the meeting MINUTES PDF can be downloaded
3. Up to 2 fallback URLs if available
"""

async def plan_node(state: AGMState) -> dict:
    ticker, year = state["ticker"], state["year"]
    retry_count = state.get("retry_count") or 0
    log.info("▶ plan | ticker=%s year=%s retry=%d", ticker, year, retry_count)

    prompt = SEARCH_PROMPT.format(ticker=ticker, year=year)

    # On retry: exclude URLs that have already been tried and failed
    failed = state.get("failed_urls")
    if failed:
        log.debug("plan | excluding %d failed URLs: %s", len(failed), failed)
        exclusion = "\n\nDO NOT return any of these URLs — they have already been tried and failed:\n"
        exclusion += "\n".join(f"- {u}" for u in failed)
        prompt += exclusion

    log.debug("plan | invoking Gemini search")
    response = await llm.ainvoke(prompt)

    # Extract citation URLs from grounding metadata
    urls = []
    grounding = response.response_metadata.get("grounding_metadata", {})
    for chunk in grounding.get("grounding_chunks", []):
        uri = chunk.get("web", {}).get("uri")
        if uri:
            urls.append(uri)

    log.debug("plan | raw grounding URLs (%d): %s", len(urls), urls)

    resolved = [await _resolve_redirect(u) for u in urls]
    filtered = [u for u in resolved if not _is_bad_url(u)]
    exchange = _extract_exchange(response.content)

    log.info("plan | found %d candidate URLs, exchange=%s", len(filtered), exchange)
    for i, url in enumerate(filtered):
        log.debug("plan | candidate[%d]: %s", i, url)

    return {
        "status": f"Found {len(filtered)} candidate URLs for {ticker} {year}",
        "page_url": filtered[0] if filtered else None,
        "fallback_urls": filtered[1:] if len(filtered) > 1 else [],
        "exchange": exchange,
    }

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
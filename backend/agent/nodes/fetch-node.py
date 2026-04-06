import httpx
from pathlib import Path
from bs4 import BeautifulSoup
from backend.agent.state import AGMState
from backend.config import settings
from backend.logger import get_logger

log = get_logger("fetch")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; VinaAGM/1.0)"
}

async def fetch_node(state: AGMState) -> dict:
    page_url = state.get("page_url")
    ticker, year = state["ticker"], state["year"]

    log.info("▶ fetch | ticker=%s year=%s url=%s", ticker, year, page_url)

    if not page_url:
        log.error("fetch | no page_url in state — plan node may have failed")
        return {"status": "ERROR: No page URL from Plan Node", "pdf_path": None}

    pdf_path = await _try_fetch_pdf(page_url, ticker, year)

    if pdf_path:
        log.info("fetch | ✓ PDF ready: %s", pdf_path)
        return {
            "status": f"PDF cached at {pdf_path}",
            "pdf_path": str(pdf_path),
            "page_url": page_url,
            "error": None,
        }

    # Download failed — add this URL to failed and try next fallback
    existing_failed = list(state.get("failed_urls") or [])
    merged_failed = list(dict.fromkeys(existing_failed + [page_url]))
    fallbacks = list(state.get("fallback_urls") or [])

    log.warning("fetch | ✗ no PDF at %s | fallbacks remaining: %d", page_url, len(fallbacks))

    if fallbacks:
        log.debug("fetch | trying next fallback: %s", fallbacks[0])
        return {
            "status": "No PDF at current URL — trying next candidate",
            "pdf_path": None,
            "page_url": fallbacks[0],
            "fallback_urls": fallbacks[1:],
            "failed_urls": merged_failed,
        }

    # All candidates exhausted — escalate to plan-level retry
    new_retry_count = (state.get("retry_count") or 0) + 1
    log.warning("fetch | all candidates exhausted — plan retry %d", new_retry_count)

    return {
        "status": f"Retry {new_retry_count}: could not find PDF at any candidate URL",
        "pdf_path": None,
        "page_url": None,
        "failed_urls": merged_failed,
        "retry_count": new_retry_count,
        "error": f"Could not find PDF after {new_retry_count} attempt(s)",
    }


async def _try_fetch_pdf(page_url: str, ticker: str, year: int) -> Path | None:
    cache_dir = Path(settings.cache_dir)
    cache_dir.mkdir(exist_ok=True)
    pdf_cache_path = cache_dir / f"{ticker}_{year}.pdf"

    if pdf_cache_path.exists():
        log.info("fetch | cache hit: %s", pdf_cache_path)
        return pdf_cache_path

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=30) as client:
        if page_url.lower().endswith(".pdf"):
            log.debug("fetch | direct PDF URL — downloading")
            return await _download_pdf(client, page_url, pdf_cache_path)

        # Step 1: fetch page, extract PDF href
        log.debug("fetch | fetching page to find PDF link: %s", page_url)
        try:
            resp = await client.get(page_url)
            resp.raise_for_status()
        except Exception as e:
            log.warning("fetch | page request failed: %s", e)
            return None

        pdf_url = _extract_pdf_href(resp.text, page_url)
        if not pdf_url:
            log.warning("fetch | no PDF href found on page: %s", page_url)
            return None

        log.debug("fetch | found PDF href: %s", pdf_url)
        # Step 2: download the PDF
        return await _download_pdf(client, pdf_url, pdf_cache_path)


def _extract_pdf_href(html: str, base_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    pdf_links = []

    for tag in soup.find_all("a", href=True):
        href = tag["href"]
        if ".pdf" in href.lower():
            # Make absolute URL if relative
            if href.startswith("http"):
                pdf_links.append(href)
            else:
                from urllib.parse import urljoin
                pdf_links.append(urljoin(base_url, href))

    if not pdf_links:
        return None

    # Prefer links containing AGM-related keywords
    keywords = ["bien-ban", "bienban", "dhcd", "dhdcd", "hop-dong", "annual"]
    for link in pdf_links:
        if any(kw in link.lower() for kw in keywords):
            return link

    return pdf_links[0]  # fallback: first PDF link found


async def _download_pdf(client: httpx.AsyncClient, url: str, path: Path) -> Path | None:
    log.debug("fetch | downloading PDF from: %s", url)
    try:
        async with client.stream("GET", url) as resp:
            resp.raise_for_status()
            with open(path, "wb") as f:
                async for chunk in resp.aiter_bytes(chunk_size=8192):
                    f.write(chunk)
        size_kb = path.stat().st_size // 1024
        log.info("fetch | downloaded %d KB → %s", size_kb, path)
        return path
    except Exception as e:
        log.warning("fetch | PDF download failed: %s", e)
        return None

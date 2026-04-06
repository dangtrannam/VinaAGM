from pathlib import Path
from pypdf import PdfReader
from backend.agent.state import AGMState
from backend.config import settings

# Vietnamese keywords that signal a Q&A / shareholder discussion section exists
QA_KEYWORDS = [
    "hỏi đáp",
    "thảo luận",
    "ý kiến cổ đông",
    "phần hỏi",
    "câu hỏi",
    "phát biểu",
    "cổ đông hỏi",
]


async def validate_node(state: AGMState) -> dict:
    pdf_path = state.get("pdf_path")
    ticker, year = state["ticker"], state["year"]

    if not pdf_path or not Path(pdf_path).exists():
        return {"status": "ERROR: No PDF to validate", "pdf_path": None}

    has_qa = _scan_for_qa_keywords(pdf_path)

    if has_qa:
        print("Validation passed — Q&A section detected")
        return {"status": "Validation passed — Q&A section detected"}

    # Wrong document — delete cached file so fetch_node re-downloads on retry
    _purge_cache(ticker, year)

    page_url = state.get("page_url")
    existing_failed = list(state.get("failed_urls") or [])
    merged_failed = list(dict.fromkeys(existing_failed + ([page_url] if page_url else [])))
    fallbacks = list(state.get("fallback_urls") or [])

    if fallbacks:
        # Still have unused candidates from this plan search — try next without a plan retry
        return {
            "status": f"Wrong document at current URL — trying next candidate",
            "pdf_path": None,
            "page_url": fallbacks[0],
            "fallback_urls": fallbacks[1:],
            "failed_urls": merged_failed,
        }

    # All candidates from this plan search exhausted — escalate to plan-level retry
    new_retry_count = (state.get("retry_count") or 0) + 1

    result = {
        "status": f"Retry {new_retry_count}: PDF has no Q&A section — trying another source",
        "pdf_path": None,
        "page_url": None,
        "failed_urls": merged_failed,
        "retry_count": new_retry_count,
        "error": f"No Q&A section found after {new_retry_count} attempt(s)",
    }
    print(result)
    return result


def _scan_for_qa_keywords(pdf_path: str) -> bool:
    """Extract raw text via pypdf (no OCR) and check for Vietnamese Q&A keywords."""
    try:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            text = (page.extract_text() or "").lower()
            if any(kw in text for kw in QA_KEYWORDS):
                return True
    except Exception:
        # If pypdf can't read it (scanned/image-only PDF), assume valid and let OCR try
        print(f"Warning: pypdf failed to read {pdf_path} — assuming valid and proceeding to OCR")
        return True
    return False


def _purge_cache(ticker: str, year: int) -> None:
    """Delete cached PDF and OCR files for this ticker/year to allow clean retry."""
    cache_dir = Path(settings.cache_dir)
    for filename in [
        f"{ticker}_{year}.pdf",
        f"{ticker}_{year}_ocr.md",
        f"{ticker}_{year}_synthesis.json",
    ]:
        path = cache_dir / filename
        if path.exists():
            path.unlink()

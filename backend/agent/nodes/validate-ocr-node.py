from pathlib import Path
from backend.agent.state import AGMState
from backend.config import settings
from backend.logger import get_logger

log = get_logger("validate_ocr")

# Same transcript-specific markers as validate_node, but applied to OCR-extracted text.
# After deepseek-ocr converts the scanned image, these keywords appear as proper text.
QA_KEYWORDS = [
    "cổ đông hỏi",
    "cổ đông đặt câu hỏi",
    "ban điều hành trả lời",
    "đại diện công ty trả lời",
    "chủ tịch đoàn trả lời",
    "hỏi đáp",
    "phần hỏi đáp",
    "ý kiến cổ đông",
    "cổ đông phát biểu",
    # OCR output can include Gemini-normalised variants
    "co dong hoi",
    "tra loi:",
    "hoi:",
]

# Minimum meaningful Q&A content length — very short OCR output means nothing useful was found
MIN_QA_CHARS = 100


async def validate_ocr_node(state: AGMState) -> dict:
    """Validate OCR output for Q&A content before expensive Gemini synthesis.

    Catches scanned PDFs that slipped through pre-OCR validate (pypdf couldn't read them).
    If OCR text has no Q&A markers, purge cache and route back to retry loop.
    """
    ocr_markdown = state.get("ocr_markdown")
    ticker, year = state["ticker"], state["year"]
    ocr_len = len(ocr_markdown.strip()) if ocr_markdown else 0

    log.info("▶ validate_ocr | ticker=%s year=%s ocr_chars=%d", ticker, year, ocr_len)

    if not ocr_markdown or ocr_len < MIN_QA_CHARS:
        log.warning("validate_ocr | ✗ OCR text too short (%d chars, min=%d) — purging and retrying", ocr_len, MIN_QA_CHARS)
        _purge_cache(ticker, year)
        return _build_retry_state(state, "OCR produced no usable text")

    text_lower = ocr_markdown.lower()
    matched_kw = next((kw for kw in QA_KEYWORDS if kw in text_lower), None)
    if matched_kw:
        log.info("validate_ocr | ✓ Q&A keyword confirmed: '%s'", matched_kw)
        return {"status": "OCR validation passed — Q&A content confirmed"}

    log.warning("validate_ocr | ✗ OCR has %d chars but no Q&A markers — purging and retrying", ocr_len)
    _purge_cache(ticker, year)
    return _build_retry_state(state, "OCR text has no Q&A section")


def _build_retry_state(state: AGMState, reason: str) -> dict:
    """Shared retry signal: advance to next fallback URL or escalate to plan-level retry."""
    page_url = state.get("page_url")
    existing_failed = list(state.get("failed_urls") or [])
    merged_failed = list(dict.fromkeys(existing_failed + ([page_url] if page_url else [])))
    fallbacks = list(state.get("fallback_urls") or [])

    if fallbacks:
        return {
            "status": f"{reason} — trying next candidate",
            "pdf_path": None,      # must clear so _route_after_validate doesn't see stale pdf_path
            "ocr_markdown": None,
            "page_url": fallbacks[0],
            "fallback_urls": fallbacks[1:],
            "failed_urls": merged_failed,
        }

    new_retry_count = (state.get("retry_count") or 0) + 1
    return {
        "status": f"Retry {new_retry_count}: {reason} — searching for another source",
        "pdf_path": None,          # clear so router sees no stale pdf_path
        "ocr_markdown": None,
        "page_url": None,
        "failed_urls": merged_failed,
        "retry_count": new_retry_count,
        "error": f"{reason} after {new_retry_count} attempt(s)",
    }


def _purge_cache(ticker: str, year: int) -> None:
    cache_dir = Path(settings.cache_dir)
    for filename in [
        f"{ticker}_{year}.pdf",
        f"{ticker}_{year}_ocr.md",
        f"{ticker}_{year}_synthesis.json",
    ]:
        path = cache_dir / filename
        if path.exists():
            path.unlink()

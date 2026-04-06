from pathlib import Path
from pypdf import PdfReader
from backend.agent.state import AGMState
from backend.config import settings
from backend.logger import get_logger

log = get_logger("validate")

# Keywords that indicate this is a meeting agenda/notice, NOT minutes — reject immediately
# (Agendas say "thảo luận" as a scheduled action item, not an actual Q&A transcript)
AGENDA_INDICATORS = [
    "tài liệu đại hội",
    "tài liệu họp đhđcđ",
    "tài liệu họp đhcđ",
    "chương trình họp",
    "nội dung chương trình đại hội",
    "tài liệu dhđcđ",
]

# Keywords found only in actual meeting minutes with a real Q&A transcript
# Deliberately excludes "thảo luận" / "câu hỏi" — both appear in agenda documents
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
]


async def validate_node(state: AGMState) -> dict:
    pdf_path = state.get("pdf_path")
    ticker, year = state["ticker"], state["year"]

    log.info("▶ validate | ticker=%s year=%s pdf=%s", ticker, year, pdf_path)

    if not pdf_path or not Path(pdf_path).exists():
        log.error("validate | PDF missing or not on disk: %s", pdf_path)
        return {"status": "ERROR: No PDF to validate", "pdf_path": None}

    has_qa = _scan_for_qa_keywords(pdf_path)

    if has_qa:
        log.info("validate | ✓ Q&A section detected")
        return {"status": "Validation passed — Q&A section detected"}

    log.warning("validate | ✗ no Q&A section — purging cache and routing to retry")
    _purge_cache(ticker, year)

    page_url = state.get("page_url")
    existing_failed = list(state.get("failed_urls") or [])
    merged_failed = list(dict.fromkeys(existing_failed + ([page_url] if page_url else [])))
    fallbacks = list(state.get("fallback_urls") or [])

    if fallbacks:
        log.debug("validate | trying next fallback: %s", fallbacks[0])
        return {
            "status": "Wrong document at current URL — trying next candidate",
            "pdf_path": None,
            "page_url": fallbacks[0],
            "fallback_urls": fallbacks[1:],
            "failed_urls": merged_failed,
        }

    new_retry_count = (state.get("retry_count") or 0) + 1
    log.warning("validate | all candidates exhausted — plan retry %d", new_retry_count)

    return {
        "status": f"Retry {new_retry_count}: PDF has no Q&A section — trying another source",
        "pdf_path": None,
        "page_url": None,
        "failed_urls": merged_failed,
        "retry_count": new_retry_count,
        "error": f"No Q&A section found after {new_retry_count} attempt(s)",
    }


def _scan_for_qa_keywords(pdf_path: str) -> bool:
    """Return True if PDF looks like AGM minutes with a real Q&A section.

    Three-stage check:
    1. If total extracted text < 200 chars, PDF is likely scanned/image-only → assume valid, let OCR try.
    2. Reject on page 1 if agenda/notice indicators found (agendas say 'thảo luận' as agenda item).
    3. Accept if transcript-specific Q&A keywords found anywhere in the document.
    Falls back to True if pypdf raises an exception (corrupted/encrypted PDF).

    Note: whitespace is normalized before matching to handle multi-line titles.
    """
    try:
        reader = PdfReader(pdf_path)
        page_texts = [page.extract_text() or "" for page in reader.pages]
        total_chars = sum(len(t) for t in page_texts)
        log.debug("validate | PDF pages=%d total_chars=%d", len(page_texts), total_chars)

        # Stage 1 — sparse text means scanned/image PDF; let OCR handle it
        if total_chars < 200:
            log.debug("validate | sparse text (%d chars) — likely scanned, deferring to OCR", total_chars)
            return True

        # Stage 2 — reject meeting agendas/notices by page 1 title
        page1_normalized = " ".join(page_texts[0].lower().split())
        matched_indicator = next((ind for ind in AGENDA_INDICATORS if ind in page1_normalized), None)
        if matched_indicator:
            log.warning("validate | agenda indicator found on page 1: '%s'", matched_indicator)
            return False

        # Stage 3 — look for Q&A transcript markers throughout the document
        for text in page_texts:
            matched_kw = next((kw for kw in QA_KEYWORDS if kw in text.lower()), None)
            if matched_kw:
                log.debug("validate | Q&A keyword matched: '%s'", matched_kw)
                return True

    except Exception as e:
        log.warning("validate | pypdf read error (%s) — assuming valid for OCR", e)
        return True

    log.debug("validate | no Q&A markers found in %d pages", len(page_texts))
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

import base64
import re
import ollama
from io import BytesIO
from pathlib import Path
from pdf2image import convert_from_path
from backend.agent.state import AGMState
from backend.config import settings
from backend.logger import get_logger

log = get_logger("ocr")

OLLAMA_MODEL = "deepseek-ocr"
MAX_OCR_PAGES = 30  # cap for first run; cache means this cost is paid once

# deepseek-ocr requires short, direct prompts — longer instructions return empty
OCR_PROMPT = "Extract all text from this image. Return only the text content."


async def ocr_node(state: AGMState) -> dict:
    pdf_path = state.get("pdf_path")
    ticker, year = state["ticker"], state["year"]

    log.info("▶ ocr | ticker=%s year=%s pdf=%s", ticker, year, pdf_path)

    if not pdf_path or not Path(pdf_path).exists():
        log.error("ocr | PDF missing: %s", pdf_path)
        return {"status": "ERROR: No PDF found", "ocr_markdown": None}

    cache_path = Path(settings.cache_dir) / f"{ticker}_{year}_ocr.md"

    if cache_path.exists():
        cached = cache_path.read_text(encoding="utf-8")
        if re.sub(r'<!--.*?-->', '', cached, flags=re.DOTALL).strip():
            log.info("ocr | cache hit: %s (%d chars)", cache_path, len(cached))
            return {"status": "OCR loaded from cache", "ocr_markdown": cached}
        log.debug("ocr | cache exists but empty — re-running OCR")

    raw_text = await _ocr_all_pages(pdf_path)

    cache_path.write_text(raw_text, encoding="utf-8")
    log.info("ocr | ✓ complete, wrote %d chars to cache", len(raw_text))
    return {"status": "OCR complete", "ocr_markdown": raw_text}


async def _ocr_all_pages(pdf_path: str) -> str:
    """OCR up to MAX_OCR_PAGES using deepseek-ocr, return combined raw text."""
    images = _pdf_to_images(pdf_path, first_page=1, last_page=MAX_OCR_PAGES)
    log.info("ocr | processing %d pages (max %d)", len(images), MAX_OCR_PAGES)
    client = ollama.AsyncClient()
    results = []
    for i, img in enumerate(images):
        log.debug("ocr | page %d/%d", i + 1, len(images))
        buf = BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        # Ollama expects images as a list of raw base64 strings (not data URIs)
        response = await client.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": OCR_PROMPT, "images": [b64]}],
        )
        page_text = response.message.content
        log.debug("ocr | page %d — extracted %d chars", i + 1, len(page_text))
        results.append(f"\n\n<!-- Page {i + 1} -->\n{page_text}")
    return "\n".join(results)


def _pdf_to_images(pdf_path: str, first_page: int, last_page: int) -> list:
    return convert_from_path(
        pdf_path,
        dpi=150,  # 150 DPI: good quality/speed balance
        first_page=first_page,
        last_page=last_page,
    )

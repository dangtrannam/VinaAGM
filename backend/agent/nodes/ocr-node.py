import base64
import ollama
from io import BytesIO
from pathlib import Path
from pdf2image import convert_from_path
from backend.agent.state import AGMState
from backend.config import settings

OLLAMA_MODEL = "deepseek-ocr"

# deepseek-ocr works best with short, direct prompts — long prompts return empty
TOC_PROMPT = 'Extract all text from this image. Return only the text content.'

OCR_PROMPT = 'Extract all text from this image. Return only the text content.'


async def ocr_node(state: AGMState) -> dict:
    pdf_path = state.get("pdf_path")
    ticker, year = state["ticker"], state["year"]

    if not pdf_path or not Path(pdf_path).exists():
        return {"status": "ERROR: No PDF found", "ocr_markdown": None}

    cache_path = Path(settings.cache_dir) / f"{ticker}_{year}_ocr.md"

    # Return cached OCR only if it contains real content beyond empty page markers
    if cache_path.exists():
        import re
        cached = cache_path.read_text(encoding="utf-8")
        real_content = re.sub(r'<!--.*?-->', '', cached, flags=re.DOTALL).strip()
        if real_content:
            return {"status": "OCR loaded from cache", "ocr_markdown": cached}

    # Pass 1: scan ToC to find Q&A page range
    page_range = await _find_qa_page_range(pdf_path)

    # Pass 2: OCR only Q&A pages
    markdown = await _ocr_pages(pdf_path, page_range[0], page_range[1])

    # Cache result
    cache_path.write_text(markdown, encoding="utf-8")

    return {
        "status": f"OCR complete. Q&A pages {page_range[0]}-{page_range[1]}",
        "qa_page_range": page_range,
        "ocr_markdown": markdown,
    }


async def _find_qa_page_range(pdf_path: str) -> tuple[int, int]:
    """OCR pages 1-5 to find Q&A section location from ToC."""
    images = _pdf_to_images(pdf_path, first_page=1, last_page=5)
    toc_text = await _ocr_images(images, prompt=TOC_PROMPT)

    import json, re
    match = re.search(r'\{.*?\}', toc_text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            return data.get("start_page", 1), data.get("end_page", 20)
        except json.JSONDecodeError:
            pass

    return 1, 20  # fallback: first 20 pages


async def _ocr_pages(pdf_path: str, start: int, end: int) -> str:
    """OCR the target page range and return combined Markdown."""
    images = _pdf_to_images(pdf_path, first_page=start, last_page=end)
    return await _ocr_images(images, prompt=OCR_PROMPT)


def _pdf_to_images(pdf_path: str, first_page: int, last_page: int) -> list:
    return convert_from_path(
        pdf_path,
        dpi=150,           # 150 DPI: good quality/speed balance
        first_page=first_page,
        last_page=last_page,
    )


async def _ocr_images(images: list, prompt: str) -> str:
    """Send images to local DeepSeek OCR via ollama client, concatenate Markdown output."""
    client = ollama.AsyncClient()
    results = []
    for i, img in enumerate(images):
        buf = BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()

        # Ollama expects images as a list of raw base64 strings in the message dict
        response = await client.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": prompt, "images": [b64]}],
        )
        results.append(f"\n\n<!-- Page {i+1} -->\n{response.message.content}")

    return "\n".join(results)
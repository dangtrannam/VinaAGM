import base64
import re
import ollama
from io import BytesIO
from pathlib import Path
from pdf2image import convert_from_path
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from backend.agent.state import AGMState
from backend.config import settings

OLLAMA_MODEL = "deepseek-ocr"
MAX_OCR_PAGES = 30  # cap for first run; cache means this cost is paid once

# deepseek-ocr requires short, direct prompts — longer instructions return empty
OCR_PROMPT = "Extract all text from this image. Return only the text content."

# Pass 3: text-only Gemini call to scope raw OCR output to Q&A section only
QA_EXTRACT_PROMPT = """From this Vietnamese AGM (Đại hội đồng cổ đông) document text, extract ONLY the Q&A or shareholder discussion section.

Look for sections with headings like: Hỏi đáp, Thảo luận, Phần hỏi đáp, Câu hỏi và trả lời, Ý kiến cổ đông

Return the Q&A text verbatim — no summarising, no restructuring. If no Q&A section is found, return the full input text."""


async def ocr_node(state: AGMState) -> dict:
    pdf_path = state.get("pdf_path")
    ticker, year = state["ticker"], state["year"]

    if not pdf_path or not Path(pdf_path).exists():
        return {"status": "ERROR: No PDF found", "ocr_markdown": None}

    cache_path = Path(settings.cache_dir) / f"{ticker}_{year}_ocr.md"

    # Return cached OCR only if it contains real content (not just empty page markers)
    if cache_path.exists():
        cached = cache_path.read_text(encoding="utf-8")
        if re.sub(r'<!--.*?-->', '', cached, flags=re.DOTALL).strip():
            return {"status": "OCR loaded from cache", "ocr_markdown": cached}

    # Pass 1+2: deepseek-ocr extracts raw text from PDF pages (image → text)
    raw_text = await _ocr_all_pages(pdf_path)

    # Pass 3: Gemini Flash scopes raw text to Q&A section only (text → targeted text)
    qa_text = await _extract_qa_section(raw_text)

    cache_path.write_text(qa_text, encoding="utf-8")
    return {"status": "OCR complete", "ocr_markdown": qa_text}


async def _ocr_all_pages(pdf_path: str) -> str:
    """OCR up to MAX_OCR_PAGES using deepseek-ocr, return combined raw text."""
    images = _pdf_to_images(pdf_path, first_page=1, last_page=MAX_OCR_PAGES)
    client = ollama.AsyncClient()
    results = []
    for i, img in enumerate(images):
        buf = BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode()
        # Ollama expects images as a list of raw base64 strings (not data URIs)
        response = await client.chat(
            model=OLLAMA_MODEL,
            messages=[{"role": "user", "content": OCR_PROMPT, "images": [b64]}],
        )
        results.append(f"\n\n<!-- Page {i + 1} -->\n{response.message.content}")
    return "\n".join(results)


async def _extract_qa_section(raw_text: str) -> str:
    """Use Gemini Flash to extract only the Q&A section from the full raw OCR text."""
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", google_api_key=settings.google_api_key, temperature=0)
    response = await llm.ainvoke([
        HumanMessage(content=f"{QA_EXTRACT_PROMPT}\n\n---\n\n{raw_text}")
    ])
    return response.content


def _pdf_to_images(pdf_path: str, first_page: int, last_page: int) -> list:
    return convert_from_path(
        pdf_path,
        dpi=150,  # 150 DPI: good quality/speed balance
        first_page=first_page,
        last_page=last_page,
    )

import json
from pathlib import Path
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.cache import SQLiteCache
from langchain.globals import set_llm_cache
from backend.agent.state import AGMState
from backend.agent.schemas import AGMOutput, QASession
from backend.config import settings
from backend.logger import get_logger

log = get_logger("synthesize")

MAX_OCR_CHARS = 50_000  # guard against context limits

# LangChain prompt-level cache: same prompt → no API call (persists across runs)
set_llm_cache(SQLiteCache(database_path=str(Path(settings.cache_dir) / ".langchain.db")))

llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=settings.google_api_key,
    temperature=0,
)
structured_llm = llm.with_structured_output(AGMOutput)

SYSTEM_PROMPT = """You are an expert analyst of Vietnamese corporate Annual General Meeting (ĐHĐCĐ) documents.

You will receive full OCR-extracted text from a meeting minutes document (Biên bản họp ĐHĐCĐ).

Your task:
1. Locate the Q&A / Hỏi đáp / shareholder discussion section within the document
2. Identify every distinct Q&A exchange in that section
3. Extract the shareholder's question and management's answer verbatim (in Vietnamese)
4. Infer the management's tone for each answer
5. Write a concise English takeaway for each exchange
6. Summarize the overall meeting vibe in 2-5 English words

Vietnamese tone vocabulary to recognize:
- "Confident": management gives direct, specific answers with data
- "Cautious": hedged language, "chúng tôi đang xem xét", "sẽ nghiên cứu"
- "Defensive": deflects criticism, changes subject
- "Evasive": doesn't answer the question directly
- "Optimistic": forward-looking language, growth projections
- "Neutral": factual, no strong tone signals

Important: The document is in Vietnamese. Preserve Vietnamese text in question/answer fields.
"""


async def synthesize_node(state: AGMState) -> dict:
    ocr_markdown = state.get("ocr_markdown")
    ticker, year = state["ticker"], state["year"]

    log.info("▶ synthesize | ticker=%s year=%s", ticker, year)

    if not ocr_markdown:
        log.error("synthesize | no OCR markdown in state")
        return {"status": "ERROR: No OCR markdown", "qa_sessions": None}

    cache_path = Path(settings.cache_dir) / f"{ticker}_{year}_synthesis.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        log.info("synthesize | cache hit — %d Q&A sessions", len(cached["qa_sessions"]))
        return {
            "status": f"Synthesis loaded from cache ({len(cached['qa_sessions'])} Q&A sessions)",
            "qa_sessions": cached["qa_sessions"],
            "final_json": cached,
        }

    text = ocr_markdown[:MAX_OCR_CHARS]
    truncated = len(ocr_markdown) > MAX_OCR_CHARS
    log.info("synthesize | invoking Gemini — %d chars%s", len(text), " (truncated)" if truncated else "")
    if truncated:
        log.warning("synthesize | OCR text truncated from %d to %d chars", len(ocr_markdown), MAX_OCR_CHARS)

    prompt = f"{SYSTEM_PROMPT}\n\n---\n\nTicker: {ticker}\nYear: {year}\n\n{text}"
    result: AGMOutput = await structured_llm.ainvoke(prompt)

    output = result.model_dump()
    cache_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    log.info("synthesize | ✓ extracted %d Q&A sessions, vibe='%s'", len(result.qa_sessions), output.get("overall_vibe"))
    return {
        "status": f"Synthesized {len(result.qa_sessions)} Q&A sessions",
        "qa_sessions": [s.model_dump() for s in result.qa_sessions],
        "final_json": output,
    }

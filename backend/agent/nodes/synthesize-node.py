import json
from pathlib import Path
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.cache import SQLiteCache
from langchain.globals import set_llm_cache
from backend.agent.state import AGMState
from backend.agent.schemas import AGMOutput, QASession
from backend.config import settings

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

You will receive the Q&A / Hỏi đáp section of a meeting minutes document in raw Markdown.

Your task:
1. Identify every distinct Q&A exchange
2. Extract the shareholder's question and management's answer verbatim (in Vietnamese)
3. Infer the management's tone for each answer
4. Write a concise English takeaway for each exchange
5. Summarize the overall meeting vibe in 2-5 English words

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
    if not ocr_markdown:
        return {"status": "ERROR: No OCR markdown", "qa_sessions": None}

    ticker, year = state["ticker"], state["year"]

    # File-level cache: skip API entirely if synthesis result already exists
    cache_path = Path(settings.cache_dir) / f"{ticker}_{year}_synthesis.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        return {
            "status": f"Synthesis loaded from cache ({len(cached['qa_sessions'])} Q&A sessions)",
            "qa_sessions": cached["qa_sessions"],
            "final_json": cached,
        }

    # Truncate to prevent context overflow
    text = ocr_markdown[:MAX_OCR_CHARS]
    prompt = f"{SYSTEM_PROMPT}\n\n---\n\nTicker: {ticker}\nYear: {year}\n\n{text}"

    result: AGMOutput = await structured_llm.ainvoke(prompt)

    output = result.model_dump()
    cache_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "status": f"Synthesized {len(result.qa_sessions)} Q&A sessions",
        "qa_sessions": [s.model_dump() for s in result.qa_sessions],
        "final_json": output,
    }

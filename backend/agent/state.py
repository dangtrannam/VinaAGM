from typing import TypedDict, Optional

class AGMState(TypedDict):
    # Input
    ticker: str
    year: int
    # Plan Node output
    page_url: Optional[str]
    exchange: Optional[str]
    fallback_urls: Optional[list[str]]
    # Fetch Node output
    pdf_path: Optional[str]
    # Retry tracking
    retry_count: Optional[int]        # incremented by fetch_node on each failure
    failed_urls: Optional[list[str]]  # all URLs tried across retries; passed to plan_node to exclude
    error: Optional[str]              # set when retries exhausted; signals terminal failure
    # OCR Node output
    qa_page_range: Optional[tuple[int, int]]
    ocr_markdown: Optional[str]
    # Synthesize Node output
    qa_sessions: Optional[list]
    # Structure Node output
    final_json: Optional[dict]
    # Streaming status (emitted to SSE)
    status: Optional[str]
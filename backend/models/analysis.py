from sqlmodel import SQLModel, Field, JSON, Column
from typing import Optional, Any
from datetime import datetime

class Analysis(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ticker: str = Field(index=True)
    year: int = Field(index=True)
    exchange: Optional[str] = None
    analyzed_at: datetime = Field(default_factory=datetime.utcnow)
    pdf_url: Optional[str] = None
    meeting_date: Optional[str] = None
    overall_vibe: Optional[str] = None
    qa_sessions: Optional[Any] = Field(default=None, sa_column=Column(JSON))
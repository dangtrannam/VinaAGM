from pydantic import BaseModel, Field
from typing import Optional


class QASession(BaseModel):
    question: str = Field(description="The shareholder's question, in Vietnamese")
    answer: str = Field(description="Management's answer, in Vietnamese")
    management_tone: str = Field(
        description="Tone of management's answer. One of: Confident, Cautious, Defensive, Evasive, Optimistic, Neutral"
    )
    takeaway: str = Field(
        description="One-sentence English summary of this Q&A exchange"
    )


class AGMOutput(BaseModel):
    ticker: str
    meeting_date: Optional[str] = Field(
        default=None,
        description="Meeting date in YYYY-MM-DD format if found, else null"
    )
    qa_sessions: list[QASession] = Field(
        description="All Q&A exchanges found in the document"
    )
    overall_vibe: str = Field(
        description="2-5 word overall tone of the meeting. e.g., 'Cautiously optimistic', 'Confident and forward-looking'"
    )

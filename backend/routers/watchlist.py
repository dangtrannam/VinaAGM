from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from backend.database import AsyncSessionLocal
from backend.models.analysis import Analysis

router = APIRouter(prefix="/watchlist")


async def get_session():
    async with AsyncSessionLocal() as session:
        yield session


class SaveAnalysisRequest(BaseModel):
    ticker: str
    year: int
    exchange: str | None = None
    pdf_url: str | None = None
    meeting_date: str | None = None
    overall_vibe: str | None = None
    qa_sessions: Any = None


@router.post("/", status_code=201)
async def save_analysis(body: SaveAnalysisRequest, session: AsyncSession = Depends(get_session)):
    """Upsert an analysis — update if ticker+year exists, insert if not."""
    result = await session.exec(
        select(Analysis).where(Analysis.ticker == body.ticker, Analysis.year == body.year)
    )
    existing = result.first()

    if existing:
        for key, val in body.model_dump().items():
            setattr(existing, key, val)
        session.add(existing)
    else:
        session.add(Analysis(**body.model_dump()))

    await session.commit()
    return {"saved": True}


@router.get("/")
async def list_watchlist(session: AsyncSession = Depends(get_session)):
    """Return all saved tickers with their most recent year's vibe."""
    result = await session.exec(select(Analysis).order_by(Analysis.ticker, Analysis.year))
    rows = result.all()
    # Group by ticker, keep latest year
    tickers: dict[str, dict] = {}
    for row in rows:
        tickers[row.ticker] = {
            "ticker": row.ticker,
            "latest_year": row.year,
            "overall_vibe": row.overall_vibe,
        }
    return list(tickers.values())


@router.get("/{ticker}")
async def get_watchlist(ticker: str, session: AsyncSession = Depends(get_session)):
    """Return all years for a ticker, sorted ascending."""
    result = await session.exec(
        select(Analysis).where(Analysis.ticker == ticker).order_by(Analysis.year)
    )
    rows = result.all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No data for {ticker}")
    return [r.model_dump() for r in rows]


@router.delete("/{ticker}/{year}", status_code=204)
async def delete_analysis(ticker: str, year: int, session: AsyncSession = Depends(get_session)):
    result = await session.exec(
        select(Analysis).where(Analysis.ticker == ticker, Analysis.year == year)
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=404)
    await session.delete(row)
    await session.commit()

from fastapi import FastAPI
from contextlib import asynccontextmanager
from backend.database import init_db
from backend.models.analysis import Analysis  # noqa: F401 — must import to register with SQLModel metadata

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()          # creates tables on startup
    yield

app = FastAPI(title="VinaAGM", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok"}
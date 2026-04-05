from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from backend.database import init_db
from backend.models.analysis import Analysis  # noqa: F401 — must import to register with SQLModel metadata
from backend.routers.analyze import router as analyze_router
from backend.routers.watchlist import router as watchlist_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()          # creates tables on startup
    yield

app = FastAPI(title="VinaAGM", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(analyze_router)
app.include_router(watchlist_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
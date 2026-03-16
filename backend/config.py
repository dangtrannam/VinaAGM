from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env relative to this file (backend/config.py → project root)
_ENV_FILE = Path(__file__).parent.parent / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE))

    openai_api_key: str
    google_api_key: str
    cache_dir: str = ".cache"
    database_url: str = "sqlite+aiosqlite:///./agm.db"

settings = Settings()
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openai_api_key: str
    google_api_key: str
    cache_dir: str = ".cache"
    database_url: str = "sqlite+aiosqlite:///./agm.db"

    class Config:
        env_file = ".env"

settings = Settings()
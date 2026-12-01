from pydantic import field_validator
from pydantic_settings import BaseSettings


def normalize_database_url(url: str) -> str:
    """Heroku/Railway/Render выдают postgres:// — для SQLAlchemy async нужен asyncpg."""
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://") and "+asyncpg" not in url:
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]
    return url


class Settings(BaseSettings):
    SECRET_KEY: str = "change-me-in-production"
    DATABASE_URL: str = "postgresql+asyncpg://voting:voting@db:5432/voting"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_db_url(cls, v: str) -> str:
        return normalize_database_url(v) if isinstance(v, str) else v

    class Config:
        env_file = ".env"


settings = Settings()
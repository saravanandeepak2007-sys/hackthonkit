from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_prefix="KIT_", extra="ignore")
    sqlite_timeout_ms: int = Field(5000, ge=1, le=60000)
    database_url: str = "sqlite:///" + (ROOT / "demo.sqlite3").as_posix()
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "StegoPy"
    secret_key: str = "dev-secret-change-me-stegopy-2025"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    database_url: str = f"sqlite:///{BASE_DIR / 'stegopy.db'}"
    upload_dir: Path = BASE_DIR / "uploads"
    pbkdf2_iterations: int = 200_000


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    (settings.upload_dir / "original").mkdir(exist_ok=True)
    (settings.upload_dir / "stego").mkdir(exist_ok=True)
    return settings

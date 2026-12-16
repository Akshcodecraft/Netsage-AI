"""
NetSage AI - Configuration
Loads all runtime configuration from environment variables (.env).
Never hardcode secrets here.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    # AI provider: "mock" or "claude"
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "mock").lower()

    # Anthropic
    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY")
    CLAUDE_MODEL: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
    CLAUDE_MAX_TOKENS: int = int(os.getenv("CLAUDE_MAX_TOKENS", "1024"))

    # Database - absolute path so seed_database.py (run from repo root) and
    # uvicorn (typically run from backend/) always point at the same file.
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'netsage.db'}"
    )

    # Paths
    DATA_DIR: Path = BASE_DIR / "data"
    CASES_CSV: Path = DATA_DIR / "cases.csv"
    RESPONSIBLE_AI_CSV: Path = DATA_DIR / "responsible_ai_log.csv"
    PROMPTS_DIR: Path = BASE_DIR / "prompts"

    # App
    APP_NAME: str = "NetSage AI"
    CORS_ORIGINS: list[str] = ["*"]  # tightened later if deployed


settings = Settings()

def using_mock_ai() -> bool:
    """True if the app should use MockAIService (no key, or explicitly requested)."""
    if settings.AI_PROVIDER == "mock":
        return True
    if settings.AI_PROVIDER == "claude" and not settings.ANTHROPIC_API_KEY:
        return True
    return False

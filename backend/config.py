import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration loaded from environment variables."""

    CAIMEX_API_KEY: str = os.getenv("CAIMEX_API_KEY", "")
    CAIMEX_BASE_URL: str = os.getenv("CAIMEX_BASE_URL", "https://api.caimex.ai/v1")
    MODEL_ID: str = os.getenv("MODEL_ID", "")

    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-change-me")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

    HASH_SALT: str = os.getenv("HASH_SALT", "dev-paysence-salt-change-me")
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", str(BASE_DIR / "paysence.db"))

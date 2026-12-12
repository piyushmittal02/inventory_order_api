import os

from dotenv import load_dotenv

load_dotenv()


class Config:

    # JWT Configuration
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    if not JWT_SECRET_KEY or not JWT_SECRET_KEY.strip():
        raise RuntimeError(
            "JWT_SECRET_KEY environment variable is required"
        )

    if len(JWT_SECRET_KEY) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must contain at least 32 characters"
        )

    # Application Configuration
    DEBUG = False

    # Database Configuration
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///app.db"
    ).strip()

    if not SQLALCHEMY_DATABASE_URI:
        raise RuntimeError(
            "DATABASE_URL cannot be empty"
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False

    # Rate Limiter Configuration
    _rate_limit_value = os.getenv(
        "RATE_LIMIT_ENABLED",
        "true"
    ).strip().lower()

    if _rate_limit_value not in ("true", "false"):
        raise RuntimeError(
            "RATE_LIMIT_ENABLED must be true or false"
        )

    RATE_LIMIT_ENABLED = _rate_limit_value == "true"

    REDIS_URL = os.getenv(
        "REDIS_URL",
        "redis://127.0.0.1:6380/0"
    ).strip()

    if RATE_LIMIT_ENABLED and not REDIS_URL:
        raise RuntimeError(
            "REDIS_URL is required when rate limiting is enabled"
        )
import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL",
    "sqlite:///app.db"
)

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = True
    
    REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://127.0.0.1:6380/0"
)
    RATE_LIMIT_ENABLED = (
    os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
)
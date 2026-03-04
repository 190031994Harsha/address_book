"""
config.py — all app settings in one place.

Values come from the .env file (or real environment variables).
Change .env to switch environments without touching source code.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Where the SQLite file lives. Override this in .env for a different DB.
    DATABASE_URL: str = "sqlite:///./address_book.db"

    # Useful for conditional logic like "only enable debug toolbar in dev"
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # These show up in the Swagger UI header
    APP_TITLE: str = "Address Book API"
    APP_DESCRIPTION: str = (
        "A REST API for managing addresses with geolocation support. "
        "Supports CRUD operations and proximity-based search."
    )
    APP_VERSION: str = "1.0.0"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# Single shared instance — import this everywhere instead of re-instantiating
settings = Settings()

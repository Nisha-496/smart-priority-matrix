"""Settings, read from environment variables or backend/.env."""
import secrets
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'priority.db').as_posix()}"
    # Without SECRET_KEY a random one is used, so logins end when the server restarts.
    secret_key: str = ""
    token_hours: int = 12
    # Set PRODUCTION=true online: cookies then require HTTPS and SECRET_KEY becomes mandatory.
    production: bool = False
    # AI is optional. Leave empty to use the built-in rule-based advisor.
    ai_base_url: str = ""
    ai_api_key: str = ""
    ai_model: str = ""
    ai_timeout: int = 90


settings = Settings()
if settings.production and len(settings.secret_key) < 32:
    raise RuntimeError("Set SECRET_KEY (at least 32 characters) when PRODUCTION=true")
if not settings.secret_key:
    settings.secret_key = secrets.token_hex(32)
# Hosting services give "postgres://" addresses; SQLAlchemy needs the driver named.
for prefix in ("postgres://", "postgresql://"):
    if settings.database_url.startswith(prefix):
        settings.database_url = "postgresql+psycopg://" + settings.database_url[len(prefix):]

"""Core configuration for Wryaith."""

from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


def _load_dotenv_if_present() -> dict[str, str]:
    """Read key=value pairs from repo-root .env if present (read-only)."""
    repo_root = Path(__file__).resolve().parents[3]
    dotenv_path = repo_root / ".env"
    values: dict[str, str] = {}
    if not dotenv_path.is_file():
        return values
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip()
    return values


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables and local .env."""

    env: str
    log_level: str
    database_url: str | None
    db_pool_size: int
    db_max_overflow: int


def get_settings() -> Settings:
    """Return current environment-backed settings without logging secrets."""
    dotenv = _load_dotenv_if_present()

    def _get(name: str, default: str | None = None) -> str | None:
        return os.getenv(name) or dotenv.get(name, default)

    return Settings(
        env=_get("WRYAITH_ENV", "development") or "development",
        log_level=_get("WRYAITH_LOG_LEVEL", "INFO") or "INFO",
        database_url=_get("DATABASE_URL"),
        db_pool_size=int(_get("DB_POOL_SIZE", "5") or "5"),
        db_max_overflow=int(_get("DB_MAX_OVERFLOW", "10") or "10"),
    )


def mask_database_url(database_url: str | None) -> str:
    """Return a redacted database URL safe for logs and reports."""
    if not database_url:
        return "<unset>"
    parts = urlsplit(database_url)
    if parts.password is None:
        return database_url
    host_part = parts.hostname or ""
    if parts.port:
        host_part = f"{host_part}:{parts.port}"
    user_part = parts.username or ""
    netloc = f"{user_part}:***@{host_part}" if user_part else host_part
    return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))

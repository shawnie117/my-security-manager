import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_origins(name: str, default: str) -> tuple[str, ...]:
    raw = os.getenv(name, default)
    return tuple(origin.strip() for origin in raw.split(",") if origin.strip())


@dataclass(frozen=True)
class Settings:
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "VAULT_DATABASE_URL", f"sqlite:///{(BASE_DIR / 'vault.db').as_posix()}"
        )
    )
    # Secure cookies are required in production. Local dev over http://localhost
    # still works in modern browsers. Tests disable this via VAULT_COOKIE_SECURE=0.
    cookie_secure: bool = field(default_factory=lambda: _env_bool("VAULT_COOKIE_SECURE", True))
    session_idle_seconds: int = field(
        default_factory=lambda: int(os.getenv("VAULT_SESSION_IDLE_MINUTES", "15")) * 60
    )
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: _env_origins(
            "VAULT_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
    )
    login_max_failures: int = 5
    login_window_seconds: int = 15 * 60
    login_lock_seconds: int = 15 * 60


settings = Settings()

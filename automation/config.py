from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - used only before requirements are installed
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"


def _manual_load_env(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_project_env() -> None:
    env_files = [
        BACKEND_DIR / ".env",
        PROJECT_ROOT / ".env",
        PROJECT_ROOT / "automation" / ".env",
    ]

    for env_file in env_files:
        if load_dotenv:
            load_dotenv(env_file, override=False)
        else:
            _manual_load_env(env_file)


@dataclass(frozen=True)
class Settings:
    strapi_url: str
    strapi_api_token: str
    source_url: str
    max_places: int
    request_timeout: int
    image_width: int
    image_height: int
    pollinations_api_key: str

    @classmethod
    def from_env(cls) -> "Settings":
        load_project_env()
        token = os.getenv("STRAPI_API_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "STRAPI_API_TOKEN bulunamadi. Backend'i bir kez baslatip bootstrap token uretimini calistirin."
            )

        return cls(
            strapi_url=os.getenv("STRAPI_URL", "http://127.0.0.1:1337").rstrip("/"),
            strapi_api_token=token,
            source_url=os.getenv("TRAVEL_SOURCE_URL", "https://tr.wikivoyage.org/wiki/%C4%B0stanbul"),
            max_places=int(os.getenv("MAX_PLACES", "6")),
            request_timeout=int(os.getenv("REQUEST_TIMEOUT", "45")),
            image_width=int(os.getenv("POLLINATIONS_WIDTH", "1024")),
            image_height=int(os.getenv("POLLINATIONS_HEIGHT", "768")),
            pollinations_api_key=os.getenv("POLLINATIONS_API_KEY", "").strip(),
        )

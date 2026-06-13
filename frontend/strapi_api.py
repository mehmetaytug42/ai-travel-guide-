from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_env() -> None:
    for env_file in [PROJECT_ROOT / "backend" / ".env", PROJECT_ROOT / ".env"]:
        if load_dotenv:
            load_dotenv(env_file, override=False)
        elif env_file.exists():
            for raw_line in env_file.read_text(encoding="utf-8").splitlines():
                if "=" in raw_line and not raw_line.strip().startswith("#"):
                    key, value = raw_line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip())


class StrapiApi:
    def __init__(self) -> None:
        load_env()
        self.base_url = os.getenv("STRAPI_URL", "http://127.0.0.1:1337").rstrip("/")
        token = os.getenv("STRAPI_API_TOKEN", "").strip()
        self.session = requests.Session()
        if token:
            self.session.headers.update({"Authorization": f"Bearer {token}"})

    def get_cities(self, locale: str) -> list[dict[str, Any]]:
        payload = self._get(
            "/api/cities",
            params={
                "locale": locale,
                "sort[0]": "name:asc",
                "pagination[pageSize]": 100,
            },
        )
        return payload.get("data", [])

    def get_places(self, city_document_id: str, locale: str) -> list[dict[str, Any]]:
        payload = self._get(
            "/api/places",
            params={
                "locale": locale,
                "filters[city][documentId][$eq]": city_document_id,
                "populate[coverImage][fields][0]": "url",
                "populate[coverImage][fields][1]": "alternativeText",
                "sort[0]": "rating:desc",
                "pagination[pageSize]": 100,
            },
        )
        return payload.get("data", [])

    def media_url(self, media: Any) -> str | None:
        if isinstance(media, dict):
            url = media.get("url")
            if url:
                return urljoin(f"{self.base_url}/", url.lstrip("/"))
            nested = media.get("data")
            if nested:
                return self.media_url(nested)
        if isinstance(media, list) and media:
            return self.media_url(media[0])
        return None

    def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        response = self.session.get(f"{self.base_url}{path}", params=params, timeout=15)
        if response.ok:
            return response.json()
        raise RuntimeError(f"Strapi API HTTP {response.status_code}: {response.text[:500]}")

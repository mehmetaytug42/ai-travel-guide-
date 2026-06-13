from __future__ import annotations

import argparse
import time
from pathlib import Path
from urllib.parse import quote

import requests

from .config import Settings
from .images import GeneratedImage
from .strapi_client import StrapiClient


WIKIPEDIA_TITLES = {
    "İstanbul Boğazı": "Bosphorus Bridge",
    "İstanbul Surları": "Walls of Constantinople",
    "Dolmabahçe Sarayı": "Dolmabahçe Palace",
    "Beylerbeyi Sarayı": "Beylerbeyi Palace",
    "Haliç": "Golden Horn Metro Bridge",
    "Galata Kulesi": "Galata Tower",
    "Eyfel Kulesi": "Eiffel Tower",
    "Louvre Muzesi": "Louvre",
    "Notre-Dame Katedrali": "Notre-Dame de Paris",
    "Montmartre ve Sacre-Coeur": "Montmartre",
    "Zafer Taki": "Arc de Triomphe",
    "Luksemburg Bahceleri": "Luxembourg Garden",
}


class WikimediaCoverClient:
    def __init__(self, timeout: int = 45) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 ai-travel-guide-codex/1.0 (local student project)",
                "Accept": "application/json,image/*",
            }
        )

    def download_cover(self, place_name: str) -> GeneratedImage:
        title = WIKIPEDIA_TITLES.get(place_name)
        if not title:
            raise RuntimeError(f"Wikipedia title mapping bulunamadi: {place_name}")

        image_url = self._summary_image_url(title)
        response = self._get_with_retry(image_url)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "image/jpeg").split(";")[0]
        if not content_type.startswith("image/"):
            raise RuntimeError(f"Wikimedia image olmayan cevap dondurdu: {content_type}")

        extension = self._extension(content_type, image_url)
        return GeneratedImage(
            filename=f"{self._slug(place_name)}-wikimedia.{extension}",
            content_type=content_type,
            content=response.content,
        )

    def _summary_image_url(self, title: str) -> str:
        response = self._get_with_retry(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "titles": title,
                "prop": "pageimages",
                "format": "json",
                "pithumbsize": "1200",
                "redirects": "1",
            },
        )
        response.raise_for_status()
        payload = response.json()
        pages = payload.get("query", {}).get("pages", {})
        page = next(iter(pages.values()), {})
        thumbnail = page.get("thumbnail")
        if thumbnail and thumbnail.get("source"):
            return thumbnail["source"]

        summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title, safe='')}"
        summary_response = self._get_with_retry(summary_url)
        summary_response.raise_for_status()
        summary_payload = summary_response.json()
        image = summary_payload.get("thumbnail") or summary_payload.get("originalimage")
        if not image or not image.get("source"):
            raise RuntimeError(f"Wikipedia image bulunamadi: {title}")
        return image["source"]

    def _get_with_retry(self, url: str, **kwargs: object) -> requests.Response:
        for attempt in range(4):
            response = self.session.get(url, timeout=self.timeout, **kwargs)
            if response.status_code != 429:
                return response

            retry_after = response.headers.get("Retry-After")
            wait_seconds = int(retry_after) if retry_after and retry_after.isdigit() else 5 + attempt * 5
            print(f"[WARN] Wikimedia 429, {wait_seconds}s bekleniyor...")
            time.sleep(wait_seconds)

        return response

    def _extension(self, content_type: str, image_url: str) -> str:
        if content_type == "image/png":
            return "png"
        if content_type == "image/webp":
            return "webp"
        suffix = Path(image_url.split("?", 1)[0]).suffix.lower().lstrip(".")
        return suffix if suffix in {"jpg", "jpeg", "png", "webp"} else "jpg"

    def _slug(self, value: str) -> str:
        return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-") or "cover"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload no-text place photos from Wikimedia to Strapi.")
    parser.add_argument("--city", choices=["Paris", "İstanbul", "all"], default="all")
    parser.add_argument(
        "--only-fallback",
        action="store_true",
        help="Sadece dosya adinda fallback gecen kapaklari degistir.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = Settings.from_env()
    strapi = StrapiClient(settings.strapi_url, settings.strapi_api_token, settings.request_timeout)
    strapi.healthcheck()
    covers = WikimediaCoverClient(timeout=settings.request_timeout)

    cities_payload = strapi.request(
        "GET",
        "/api/cities",
        params={
            "locale": "tr",
            "pagination[pageSize]": 100,
        },
    )

    updated = 0
    for city in cities_payload.get("data", []):
        if args.city != "all" and city.get("name") != args.city:
            continue
        places_payload = strapi.request(
            "GET",
            "/api/places",
            params={
                "locale": "tr",
                "filters[city][documentId][$eq]": city["documentId"],
                "populate[city]": "true",
                "populate[coverImage]": "true",
                "pagination[pageSize]": 100,
            },
        )
        for place in places_payload.get("data", []):
            place_name = place.get("name", "")
            cover = place.get("coverImage")
            cover_url = cover.get("url", "") if isinstance(cover, dict) else ""
            if args.only_fallback and "fallback" not in cover_url:
                print(f"[INFO] Wikimedia kapak zaten var: {place_name}")
                continue

            try:
                print(f"[INFO] Wikimedia kapak indiriliyor: {place_name}")
                image = covers.download_cover(place_name)
                media_id = strapi.upload_place_cover(place, image, alt_text=place_name)
                strapi.sync_place_shared_fields(place["documentId"], city["documentId"], media_id)
                updated += 1
                time.sleep(2)
            except Exception as exc:
                print(f"[ERROR] Kapak yuklenemedi ({place_name}): {exc}")

    print(f"[DONE] Wikimedia cover updated={updated}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

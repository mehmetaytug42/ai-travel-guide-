from __future__ import annotations

from .config import Settings
from .strapi_client import StrapiClient


def main() -> int:
    settings = Settings.from_env()
    client = StrapiClient(settings.strapi_url, settings.strapi_api_token, settings.request_timeout)
    client.healthcheck()

    payload = client.request(
        "GET",
        "/api/places",
        params={
            "locale": "tr",
            "populate[city]": "true",
            "populate[coverImage]": "true",
            "pagination[pageSize]": 200,
        },
    )

    synced = 0
    skipped = 0
    for place in payload.get("data", []):
        city = place.get("city")
        if not isinstance(city, dict) or not city.get("documentId"):
            skipped += 1
            print(f"[WARN] City iliskisi olmayan TR place atlandi: {place.get('name')}")
            continue

        cover = place.get("coverImage")
        cover_id = cover.get("id") if isinstance(cover, dict) else None
        client.sync_place_shared_fields(place["documentId"], city["documentId"], cover_id)
        synced += 1
        print(f"[OK] EN iliskiler senkronize edildi: {place.get('name')}")

    print(f"[DONE] sync={synced}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import argparse

from .config import Settings
from .images import PollinationsImageClient
from .strapi_client import StrapiClient


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Regenerate and re-upload place cover images.")
    parser.add_argument(
        "--only-missing-or-svg",
        action="store_true",
        help="Sadece gorseli olmayan veya SVG kapagi olan mekanlari guncelle.",
    )
    return parser.parse_args()


def should_update(place: dict, only_missing_or_svg: bool) -> bool:
    if not only_missing_or_svg:
        return True
    cover = place.get("coverImage")
    if not isinstance(cover, dict) or not cover.get("url"):
        return True
    return str(cover["url"]).lower().endswith(".svg")


def main() -> int:
    args = parse_args()
    settings = Settings.from_env()
    client = StrapiClient(settings.strapi_url, settings.strapi_api_token, settings.request_timeout)
    client.healthcheck()
    image_client = PollinationsImageClient(
        width=settings.image_width,
        height=settings.image_height,
        timeout=settings.request_timeout,
        api_key=settings.pollinations_api_key,
    )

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

    updated = 0
    skipped = 0
    for place in payload.get("data", []):
        if not should_update(place, args.only_missing_or_svg):
            skipped += 1
            print(f"[INFO] JPG/PNG kapak zaten var: {place.get('name')}")
            continue

        city = place.get("city")
        if not isinstance(city, dict) or not city.get("documentId"):
            skipped += 1
            print(f"[WARN] City iliskisi olmayan place atlandi: {place.get('name')}")
            continue

        city_name = city.get("name", "travel city")
        print(f"[INFO] Kapak uretiliyor/yukleniyor: {place.get('name')}")
        image = image_client.generate_for_place(place.get("name", "place"), city_name)
        media_id = client.upload_place_cover(place, image, alt_text=place.get("name", "place"))
        client.sync_place_shared_fields(place["documentId"], city["documentId"], media_id)
        updated += 1

    print(f"[DONE] updated={updated}, skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

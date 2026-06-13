from __future__ import annotations

import argparse

from .config import Settings
from .images import PollinationsImageClient
from .scraper import TravelScraper
from .strapi_client import StrapiClient
from .translator import TextTranslator


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape, enrich, image, and seed Strapi travel guide data.")
    parser.add_argument("--limit", type=int, default=None, help="Seed edilecek maksimum mekan sayisi.")
    parser.add_argument("--skip-images", action="store_true", help="Pollinations gorsel uretimini atla.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = Settings.from_env()
    limit = args.limit or settings.max_places

    print("[INFO] Strapi baglantisi kontrol ediliyor...")
    client = StrapiClient(settings.strapi_url, settings.strapi_api_token, settings.request_timeout)
    client.healthcheck()

    print(f"[INFO] Veri kaynagi okunuyor: {settings.source_url}")
    guide = TravelScraper(settings.source_url, settings.request_timeout).scrape(limit)

    translator = TextTranslator()
    guide.city.name_en = translator.to_english(guide.city.name)
    guide.city.country_en = translator.to_english(guide.city.country)
    guide.city.short_info_en = translator.to_english(guide.city.short_info)

    print("[INFO] City kaydi Strapi'ye yaziliyor...")
    city_document = client.ensure_city(guide.city)

    image_client = PollinationsImageClient(
        width=settings.image_width,
        height=settings.image_height,
        timeout=settings.request_timeout,
        api_key=settings.pollinations_api_key,
    )

    for place in guide.places:
        try:
            print(f"[INFO] Isleniyor: {place.name}")
            place.name_en = translator.to_english(place.name)
            place.description_en = translator.to_english(place.description)
            place_document = client.ensure_place(place, city_document["documentId"])

            if args.skip_images or client.place_has_cover(place_document):
                print(f"[INFO] Gorsel atlandi: {place.name}")
                continue

            image = image_client.generate_for_place(place.name, guide.city.name)
            media_id = client.upload_place_cover(place_document, image, alt_text=place.name)
            client.sync_place_shared_fields(place_document["documentId"], city_document["documentId"], media_id)
        except Exception as exc:
            print(f"[ERROR] Mekan islenemedi ({place.name}): {exc}")

    print("[DONE] Otomasyon tamamlandi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

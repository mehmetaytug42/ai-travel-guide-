from __future__ import annotations

from .config import Settings
from .images import PollinationsImageClient
from .models import CitySeed, PlaceSeed
from .strapi_client import StrapiClient


def build_city() -> CitySeed:
    return CitySeed(
        name="Paris",
        country="Fransa",
        short_info=(
            "Paris, Seine Nehri kiyisinda yer alan; sanati, tarihi mimarisi, kafeleri, "
            "muzeleri ve romantik sokak dokusuyla Avrupa'nin en cok ziyaret edilen sehirlerinden biridir."
        ),
        name_en="Paris",
        country_en="France",
        short_info_en=(
            "Paris sits on the banks of the Seine and is one of Europe's most visited cities, "
            "known for its art, historic architecture, cafes, museums, and romantic streets."
        ),
    )


def build_places() -> list[PlaceSeed]:
    return [
        PlaceSeed(
            name="Eyfel Kulesi",
            description=(
                "Paris'in en ikonik simgesi olan Eyfel Kulesi, Champ de Mars uzerinde yer alir. "
                "Seyir katlarindan sehrin panoramik manzarasi izlenebilir."
            ),
            rating=4.9,
            source_url="manual",
            name_en="Eiffel Tower",
            description_en=(
                "The Eiffel Tower is Paris' most iconic landmark, standing on the Champ de Mars. "
                "Its observation decks offer sweeping panoramic views of the city."
            ),
        ),
        PlaceSeed(
            name="Louvre Muzesi",
            description=(
                "Louvre Muzesi, Mona Lisa ve Venus de Milo gibi dunyaca unlu eserleri barindiran "
                "dev bir sanat ve tarih koleksiyonudur."
            ),
            rating=4.8,
            source_url="manual",
            name_en="Louvre Museum",
            description_en=(
                "The Louvre Museum is a vast art and history collection, home to world-famous works "
                "such as the Mona Lisa and Venus de Milo."
            ),
        ),
        PlaceSeed(
            name="Notre-Dame Katedrali",
            description=(
                "Notre-Dame Katedrali, gotik mimarisi ve Ile de la Cite'deki tarihi konumuyla "
                "Paris'in en etkileyici yapilarindan biridir."
            ),
            rating=4.7,
            source_url="manual",
            name_en="Notre-Dame Cathedral",
            description_en=(
                "Notre-Dame Cathedral is one of Paris' most impressive monuments, known for its "
                "Gothic architecture and historic setting on the Ile de la Cite."
            ),
        ),
        PlaceSeed(
            name="Montmartre ve Sacre-Coeur",
            description=(
                "Montmartre, ressamlar meydani, tas sokaklari ve Sacre-Coeur Bazilikasi ile "
                "Paris'in en karakterli tepelerinden biridir."
            ),
            rating=4.7,
            source_url="manual",
            name_en="Montmartre and Sacre-Coeur",
            description_en=(
                "Montmartre is one of Paris' most atmospheric hills, loved for its artists' square, "
                "cobblestone streets, and the Sacre-Coeur Basilica."
            ),
        ),
        PlaceSeed(
            name="Zafer Taki",
            description=(
                "Zafer Taki, Champs-Elysees'nin sonunda yer alan anitsal bir yapidir. "
                "Terasindan Paris'in buyuk bulvarlari gorulebilir."
            ),
            rating=4.6,
            source_url="manual",
            name_en="Arc de Triomphe",
            description_en=(
                "The Arc de Triomphe is a monumental landmark at the end of the Champs-Elysees, "
                "with a terrace overlooking Paris' grand avenues."
            ),
        ),
        PlaceSeed(
            name="Luksemburg Bahceleri",
            description=(
                "Luksemburg Bahceleri, heykelleri, havuzlari ve yuruyus alanlariyla sehrin "
                "en huzurlu yesil duraklarindan biridir."
            ),
            rating=4.6,
            source_url="manual",
            name_en="Luxembourg Gardens",
            description_en=(
                "The Luxembourg Gardens are one of the city's calmest green escapes, with statues, "
                "fountains, lawns, and walking paths."
            ),
        ),
    ]


def main() -> int:
    settings = Settings.from_env()
    client = StrapiClient(settings.strapi_url, settings.strapi_api_token, settings.request_timeout)
    client.healthcheck()

    city = build_city()
    city_document = client.ensure_city(city)
    image_client = PollinationsImageClient(
        width=settings.image_width,
        height=settings.image_height,
        timeout=settings.request_timeout,
        api_key=settings.pollinations_api_key,
    )

    for place in build_places():
        place_document = client.ensure_place(place, city_document["documentId"])
        if client.place_has_cover(place_document):
            print(f"[INFO] Gorsel zaten var: {place.name}")
            cover = place_document.get("coverImage")
            cover_id = cover.get("id") if isinstance(cover, dict) else None
            client.sync_place_shared_fields(place_document["documentId"], city_document["documentId"], cover_id)
            continue
        image = image_client.generate_for_place(place.name_en or place.name, city.name_en or city.name)
        media_id = client.upload_place_cover(place_document, image, alt_text=place.name)
        client.sync_place_shared_fields(place_document["documentId"], city_document["documentId"], media_id)

    print("[DONE] Paris sehir ve mekan kayitlari hazir.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

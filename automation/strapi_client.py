from __future__ import annotations

import json
from typing import Any

import requests

from .images import GeneratedImage
from .models import CitySeed, PlaceSeed


class StrapiClient:
    def __init__(self, base_url: str, token: str, timeout: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }
        )

    def healthcheck(self) -> None:
        response = requests.get(f"{self.base_url}/_health", timeout=5)
        if response.status_code not in {200, 204}:
            raise RuntimeError(f"Strapi healthcheck basarisiz: HTTP {response.status_code}")

    def ensure_city(self, city: CitySeed) -> dict[str, Any]:
        existing = self.find_by_name("cities", city.name, "tr")
        data = {
            "name": city.name,
            "country": city.country,
            "shortInfo": city.short_info,
        }

        if existing:
            document = self.update_document("cities", existing["documentId"], data, locale="tr")
            print(f"[OK] City guncellendi: {city.name}")
        else:
            document = self.create_document("cities", data, locale="tr")
            print(f"[OK] City olusturuldu: {city.name}")

        self.update_document(
            "cities",
            document["documentId"],
            {
                "name": city.name_en or city.name,
                "country": city.country_en or city.country,
                "shortInfo": city.short_info_en or city.short_info,
            },
            locale="en",
        )
        print(f"[OK] City EN lokalizasyonu hazir: {city.name}")
        return document

    def ensure_place(self, place: PlaceSeed, city_document_id: str) -> dict[str, Any]:
        relation_tr = {"connect": [{"documentId": city_document_id, "locale": "tr"}]}
        relation_en = {"connect": [{"documentId": city_document_id, "locale": "en"}]}
        data = {
            "name": place.name,
            "description": place.description,
            "rating": place.rating,
            "city": relation_tr,
        }

        existing = self.find_by_name("places", place.name, "tr", populate="coverImage")
        if existing:
            document = self.update_document("places", existing["documentId"], data, locale="tr")
            print(f"[OK] Place guncellendi: {place.name}")
        else:
            document = self.create_document("places", data, locale="tr")
            print(f"[OK] Place olusturuldu: {place.name}")

        en_data: dict[str, Any] = {
            "name": place.name_en or place.name,
            "description": place.description_en or place.description,
            "city": relation_en,
        }
        if existing and isinstance(existing.get("coverImage"), dict) and existing["coverImage"].get("id"):
            en_data["coverImage"] = existing["coverImage"]["id"]

        self.update_document("places", document["documentId"], en_data, locale="en")
        print(f"[OK] Place EN lokalizasyonu hazir: {place.name}")
        return self.get_document("places", document["documentId"], locale="tr", populate="coverImage")

    def upload_place_cover(self, place_document: dict[str, Any], image: GeneratedImage, alt_text: str) -> int:
        numeric_id = place_document.get("id")
        if not numeric_id:
            raise RuntimeError("Place numeric id bulunamadi; /api/upload refId icin gerekli.")

        file_info = {
            "name": image.filename,
            "alternativeText": alt_text,
            "caption": f"AI generated cover for {alt_text}",
        }
        files = {
            "files": (image.filename, image.content, image.content_type),
        }
        data = {
            "ref": "api::place.place",
            "refId": str(numeric_id),
            "field": "coverImage",
            "fileInfo": json.dumps(file_info),
        }
        response = self.session.post(
            f"{self.base_url}/api/upload",
            data=data,
            files=files,
            timeout=self.timeout,
        )
        payload = self._handle_response(response)
        if not payload or not isinstance(payload, list):
            raise RuntimeError("/api/upload beklenmeyen cevap dondurdu.")
        upload_id = int(payload[0]["id"])
        print(f"[OK] Media Library yuklendi ve Place ile iliskilendi: media_id={upload_id}")
        return upload_id

    def sync_place_shared_fields(self, place_document_id: str, city_document_id: str, cover_image_id: int | None) -> None:
        data: dict[str, Any] = {
            "city": {"connect": [{"documentId": city_document_id, "locale": "en"}]},
        }
        if cover_image_id:
            data["coverImage"] = cover_image_id
        self.update_document("places", place_document_id, data, locale="en")

    def place_has_cover(self, place_document: dict[str, Any]) -> bool:
        cover = place_document.get("coverImage")
        if isinstance(cover, dict):
            return bool(cover.get("id") or cover.get("url"))
        if isinstance(cover, list):
            return bool(cover)
        return False

    def find_by_name(
        self,
        collection: str,
        name: str,
        locale: str,
        populate: str | None = None,
    ) -> dict[str, Any] | None:
        params: dict[str, Any] = {
            "locale": locale,
            "filters[name][$eq]": name,
            "pagination[pageSize]": 1,
        }
        if populate:
            params["populate"] = populate
        payload = self.request("GET", f"/api/{collection}", params=params)
        rows = payload.get("data", [])
        return rows[0] if rows else None

    def get_document(
        self,
        collection: str,
        document_id: str,
        locale: str,
        populate: str | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"locale": locale}
        if populate:
            params["populate"] = populate
        payload = self.request("GET", f"/api/{collection}/{document_id}", params=params)
        return payload["data"]

    def create_document(self, collection: str, data: dict[str, Any], locale: str) -> dict[str, Any]:
        payload = self.request("POST", f"/api/{collection}", params={"locale": locale}, json={"data": data})
        return payload["data"]

    def update_document(
        self,
        collection: str,
        document_id: str,
        data: dict[str, Any],
        locale: str,
    ) -> dict[str, Any]:
        payload = self.request(
            "PUT",
            f"/api/{collection}/{document_id}",
            params={"locale": locale},
            json={"data": data},
        )
        return payload["data"]

    def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        response = self.session.request(
            method,
            f"{self.base_url}{path}",
            timeout=self.timeout,
            **kwargs,
        )
        return self._handle_response(response)

    def _handle_response(self, response: requests.Response) -> Any:
        if response.ok:
            if not response.content:
                return {}
            return response.json()

        body = response.text[:1200]
        raise RuntimeError(f"Strapi API hatasi HTTP {response.status_code}: {body}")

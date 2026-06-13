from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

import requests
from bs4 import BeautifulSoup, Tag

from .models import CitySeed, PlaceSeed


DEFAULT_PLACES = [
    "İstanbul Boğazı",
    "Dolmabahçe Sarayı",
    "Galata Kulesi",
    "Kız Kulesi",
    "Sultanahmet Meydanı",
    "Gülhane Parkı",
]


@dataclass
class ScrapedGuide:
    city: CitySeed
    places: list[PlaceSeed]


class TravelScraper:
    def __init__(self, source_url: str, timeout: int = 30) -> None:
        self.source_url = source_url
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "ai-travel-guide-codex/1.0 (+https://localhost)",
                "Accept": "text/html,application/xhtml+xml",
            }
        )

    def scrape(self, limit: int) -> ScrapedGuide:
        try:
            html = self._fetch_html()
            soup = BeautifulSoup(html, "html.parser")
            short_info = self._extract_short_info(soup)
            names = self._extract_place_names(soup)
        except Exception as exc:
            print(f"[WARN] Scrape kaynagi kullanilamadi, demo veriye geciliyor: {exc}")
            short_info = self._fallback_short_info()
            names = DEFAULT_PLACES

        place_names = self._prioritize_places(self._clean_unique(names))[:limit] or DEFAULT_PLACES[:limit]
        places = [
            PlaceSeed(
                name=name,
                description=self._build_description(name),
                rating=min(5.0, round(4.35 + (index % 6) * 0.1, 1)),
                source_url=self.source_url,
            )
            for index, name in enumerate(place_names)
        ]

        return ScrapedGuide(
            city=CitySeed(
                name="İstanbul",
                country="Türkiye",
                short_info=short_info,
            ),
            places=places,
        )

    def _fetch_html(self) -> str:
        response = self.session.get(self.source_url, timeout=self.timeout)
        response.raise_for_status()
        response.encoding = response.encoding or "utf-8"
        return response.text

    def _extract_short_info(self, soup: BeautifulSoup) -> str:
        content = self._content_root(soup)
        paragraphs = [
            self._clean_text(p.get_text(" ", strip=True))
            for p in content.select("p")
            if len(self._clean_text(p.get_text(" ", strip=True))) > 120
        ]
        if paragraphs:
            return paragraphs[0][:500]
        return self._fallback_short_info()

    def _extract_place_names(self, soup: BeautifulSoup) -> list[str]:
        content = self._content_root(soup)
        from_see_section = list(self._iter_see_section_items(content))
        if from_see_section:
            return from_see_section

        names = []
        for item in content.select(".mw-parser-output li, main li"):
            text = self._clean_text(item.get_text(" ", strip=True))
            if self._looks_like_place_name(text):
                names.append(text)
        return names

    def _iter_see_section_items(self, content: Tag) -> Iterable[str]:
        headings = content.select("h2, h3")
        see_heading = next(
            (
                heading
                for heading in headings
                if self._clean_text(heading.get_text(" ", strip=True)).casefold() in {"gor", "gör", "see"}
            ),
            None,
        )
        if not see_heading:
            return []

        items = []
        node = see_heading.find_next_sibling()
        while node and node.name != "h2":
            if isinstance(node, Tag):
                for item in node.select("li"):
                    text = self._clean_text(item.get_text(" ", strip=True))
                    if self._looks_like_place_name(text):
                        items.append(text)
            node = node.find_next_sibling()
        return items

    def _content_root(self, soup: BeautifulSoup) -> Tag:
        return (
            soup.select_one("#mw-content-text .mw-parser-output")
            or soup.select_one("article")
            or soup.select_one("main")
            or soup
        )

    def _looks_like_place_name(self, text: str) -> bool:
        if not 4 <= len(text) <= 80:
            return False
        banned = {"havayolu", "demiryolu", "karayolu", "metro", "tramvay", "ietT".casefold()}
        normalized = text.casefold()
        if normalized in banned:
            return False
        if any(token in normalized for token in ["http", "otobus", "uçak", "bilet", "tarife"]):
            return False
        return bool(re.search(r"[A-Za-zÀ-ž]", text))

    def _clean_unique(self, names: Iterable[str]) -> list[str]:
        seen = set()
        cleaned = []
        for name in names:
            normalized = self._clean_text(name)
            if not normalized:
                continue
            key = normalized.casefold()
            if key not in seen:
                seen.add(key)
                cleaned.append(normalized)
        return cleaned

    def _prioritize_places(self, names: list[str]) -> list[str]:
        keywords = [
            "Sarayı",
            "Kulesi",
            "Meydanı",
            "Parkı",
            "Camii",
            "Boğazı",
            "Surları",
            "Haliç",
        ]

        def score(indexed_name: tuple[int, str]) -> tuple[int, int]:
            index, name = indexed_name
            return (0 if any(keyword in name for keyword in keywords) else 1, index)

        return [name for _, name in sorted(enumerate(names), key=score)]

    def _clean_text(self, text: str) -> str:
        text = re.sub(r"\[[^\]]+\]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip(" -:")

    def _build_description(self, place_name: str) -> str:
        return (
            f"{place_name}, Istanbul gezi rotalarinda one cikan duraklardan biridir. "
            "Tarihi, kulturel dokusu ve sehir manzarasiyla ziyaretcilere guclu bir gezi deneyimi sunar."
        )

    def _fallback_short_info(self) -> str:
        return (
            "Istanbul, Avrupa ve Asya'yi birlestiren konumu, tarihi yarimadasi, bogaz manzaralari "
            "ve cok katmanli kulturel mirasiyla dunyanin en dikkat cekici gezi sehirlerinden biridir."
        )

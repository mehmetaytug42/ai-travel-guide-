from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CitySeed:
    name: str
    country: str
    short_info: str
    name_en: str = ""
    country_en: str = ""
    short_info_en: str = ""


@dataclass
class PlaceSeed:
    name: str
    description: str
    rating: float
    source_url: str
    name_en: str = ""
    description_en: str = ""

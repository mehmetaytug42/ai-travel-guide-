from __future__ import annotations

import re
from io import BytesIO
from dataclasses import dataclass
from urllib.parse import quote

import requests


@dataclass
class GeneratedImage:
    filename: str
    content_type: str
    content: bytes


class PollinationsImageClient:
    def __init__(
        self,
        width: int = 1024,
        height: int = 768,
        timeout: int = 45,
        api_key: str = "",
    ) -> None:
        self.width = width
        self.height = height
        self.timeout = timeout
        self.api_key = api_key

    def generate_for_place(self, place_name: str, city_name: str) -> GeneratedImage:
        prompt = (
            f"realistic travel guide cover photo of {place_name} in {city_name}, "
            "touristic landscape, natural light, detailed architecture, no text, no logo"
        )
        errors = []
        for url in self._candidate_urls(prompt):
            try:
                response = requests.get(url, headers=self._headers(), timeout=self.timeout)
                response.raise_for_status()
                content_type = response.headers.get("Content-Type", "image/jpeg").split(";")[0]
                if not content_type.startswith("image/"):
                    raise RuntimeError(f"Image olmayan cevap: {content_type}")

                extension = "png" if content_type == "image/png" else "jpg"
                return GeneratedImage(
                    filename=f"{self._slug(place_name)}.{extension}",
                    content_type=content_type,
                    content=response.content,
                )
            except Exception as exc:
                errors.append(f"{url}: {exc}")

        print("[WARN] Pollinations gorsel uretimi basarisiz. Yerel demo gorsel uretiliyor.")
        for error in errors:
            print(f"[WARN] {error}")
        return self._fallback_image(place_name, city_name)

    def _candidate_urls(self, prompt: str) -> list[str]:
        encoded = quote(prompt)
        urls = [
            f"https://gen.pollinations.ai/image/{encoded}?model=flux&width={self.width}&height={self.height}",
            f"https://image.pollinations.ai/prompt/{encoded}?model=flux&width={self.width}&height={self.height}",
        ]
        if self.api_key:
            urls = [f"{url}&key={quote(self.api_key)}" for url in urls]
        return urls

    def _headers(self) -> dict[str, str]:
        if not self.api_key:
            return {}
        return {"Authorization": f"Bearer {self.api_key}"}

    def _fallback_image(self, place_name: str, city_name: str) -> GeneratedImage:
        try:
            from PIL import Image, ImageDraw, ImageFont
        except ImportError:
            svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}">
  <rect width="100%" height="100%" fill="#0f766e"/>
  <circle cx="{self.width * 0.22}" cy="{self.height * 0.32}" r="{self.height * 0.18}" fill="#99f6e4" opacity="0.35"/>
  <circle cx="{self.width * 0.72}" cy="{self.height * 0.48}" r="{self.height * 0.26}" fill="#38bdf8" opacity="0.25"/>
  <path d="M0 {self.height * 0.78} C {self.width * 0.22} {self.height * 0.62}, {self.width * 0.48} {self.height * 0.86}, {self.width} {self.height * 0.68} L {self.width} {self.height} L 0 {self.height} Z" fill="#134e4a" opacity="0.5"/>
</svg>"""
            return GeneratedImage(
                filename=f"{self._slug(place_name)}-fallback.svg",
                content_type="image/svg+xml",
                content=svg.encode("utf-8"),
            )

        image = Image.new("RGB", (self.width, self.height), "#0f766e")
        draw = ImageDraw.Draw(image)
        for y in range(self.height):
            shade = int(30 + (y / max(1, self.height)) * 80)
            draw.line((0, y, self.width, y), fill=(15, 118 - shade // 6, 110 + shade // 5))

        draw.ellipse(
            (self.width * 0.12, self.height * 0.16, self.width * 0.42, self.height * 0.56),
            fill=(153, 246, 228),
        )
        draw.ellipse(
            (self.width * 0.56, self.height * 0.28, self.width * 0.92, self.height * 0.76),
            fill=(56, 189, 248),
        )
        draw.polygon(
            [
                (0, self.height * 0.76),
                (self.width * 0.24, self.height * 0.62),
                (self.width * 0.54, self.height * 0.82),
                (self.width, self.height * 0.66),
                (self.width, self.height),
                (0, self.height),
            ],
            fill=(19, 78, 74),
        )

        output = BytesIO()
        image.save(output, format="JPEG", quality=88)
        return GeneratedImage(
            filename=f"{self._slug(place_name)}-fallback.jpg",
            content_type="image/jpeg",
            content=output.getvalue(),
        )

    def _slug(self, value: str) -> str:
        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9]+", "-", value)
        return value.strip("-") or "place-cover"

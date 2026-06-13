from __future__ import annotations

from deep_translator import GoogleTranslator


class TextTranslator:
    def __init__(self, source: str = "tr", target: str = "en") -> None:
        self.translator = GoogleTranslator(source=source, target=target)

    def to_english(self, text: str) -> str:
        if not text:
            return text
        try:
            return self.translator.translate(text)
        except Exception as exc:
            print(f"[WARN] Ceviri basarisiz, orijinal metin kullaniliyor: {exc}")
            return text

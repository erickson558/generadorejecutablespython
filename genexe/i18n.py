from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class TranslationCatalog:
    # Keep translations external so adding languages does not require code changes.
    def __init__(self, locales_dir: Path, default_language: str = "es") -> None:
        self._locales_dir = locales_dir
        self._translations = self._load_translations()
        fallback_language = default_language if default_language in self._translations else "es"
        if fallback_language not in self._translations and self._translations:
            fallback_language = next(iter(self._translations))
        self._default_language = fallback_language
        self._language = fallback_language

    def _load_translations(self) -> dict[str, dict[str, str]]:
        translations: dict[str, dict[str, str]] = {}
        if not self._locales_dir.exists():
            return translations

        for file_path in sorted(self._locales_dir.glob("*.json")):
            try:
                payload = json.loads(file_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(payload, dict):
                translations[file_path.stem] = {
                    str(key): str(value) for key, value in payload.items() if value is not None
                }
        return translations

    @property
    def language(self) -> str:
        return self._language

    def set_language(self, language: str) -> str:
        if language in self._translations:
            self._language = language
        else:
            self._language = self._default_language
        return self._language

    def available_languages(self) -> dict[str, str]:
        return {
            code: payload.get("language_name", code.upper())
            for code, payload in sorted(self._translations.items())
        }

    def text(self, key: str, **kwargs: Any) -> str:
        current = self._translations.get(self._language, {})
        fallback = self._translations.get(self._default_language, {})
        template = current.get(key) or fallback.get(key) or key
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
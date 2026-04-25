from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

DEFAULT_SKIP_MODULES = [
    "ast",
    "csv",
    "datetime",
    "glob",
    "json",
    "logging",
    "os",
    "re",
    "shlex",
    "shutil",
    "subprocess",
    "sys",
    "threading",
    "traceback",
    "zipfile",
]


@dataclass(slots=True)
class AppConfig:
    py_file: str = ""
    icon_file: str = ""
    language: str = "es"
    console_option: bool = False
    version: int = 1
    extra_params: str = ""
    exe_title: str = ""
    window_geometry: str = "800x900"
    theme: str = "light"
    real_base_prefix: str = sys.base_prefix
    skip_modules: list[str] = field(default_factory=lambda: list(DEFAULT_SKIP_MODULES))

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "AppConfig":
        # Load only known fields so older or future config files remain compatible.
        config = cls()
        for item in fields(cls):
            if item.name in raw and raw[item.name] is not None:
                setattr(config, item.name, raw[item.name])
        if not isinstance(config.language, str) or not config.language.strip():
            config.language = "es"
        if not isinstance(config.skip_modules, list):
            config.skip_modules = list(DEFAULT_SKIP_MODULES)
        else:
            config.skip_modules = [str(module) for module in config.skip_modules if module]
        return config

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ConfigStore:
    def __init__(self, config_file: Path) -> None:
        self._config_file = config_file

    @property
    def path(self) -> Path:
        return self._config_file

    def load(self) -> AppConfig:
        if not self._config_file.exists():
            return AppConfig()
        try:
            raw = json.loads(self._config_file.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return AppConfig.from_dict(raw)
        except (OSError, json.JSONDecodeError):
            pass
        return AppConfig()

    def save(self, config: AppConfig) -> None:
        self._config_file.parent.mkdir(parents=True, exist_ok=True)
        self._config_file.write_text(
            json.dumps(config.to_dict(), indent=4, ensure_ascii=False),
            encoding="utf-8",
        )


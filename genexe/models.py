from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class BuildRequest:
    py_file: Path
    icon_file: Path | None = None
    console: bool = False
    exe_name: str = ""
    extra_params: str = ""
    skip_modules: set[str] = field(default_factory=set)
    base_prefix: Path = field(default_factory=lambda: Path(sys.base_prefix))

    @property
    def normalized_exe_name(self) -> str:
        normalized = self.exe_name.strip()
        return normalized or self.py_file.stem


@dataclass(slots=True)
class DependencyPlan:
    imported_modules: set[str] = field(default_factory=set)
    local_modules: set[str] = field(default_factory=set)
    search_paths: list[Path] = field(default_factory=list)
    third_party_modules: set[str] = field(default_factory=set)
    collect_all: set[str] = field(default_factory=set)
    hidden_imports: set[str] = field(default_factory=set)
    copy_metadata: set[str] = field(default_factory=set)
    add_data: list[tuple[Path, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    includes_tkinter: bool = False
    includes_playwright: bool = False


@dataclass(slots=True)
class BuildResult:
    command: list[str]
    output_exe: Path
    duration_seconds: float
    dependency_plan: DependencyPlan


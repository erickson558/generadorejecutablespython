from __future__ import annotations

import ast
import importlib.util
import os
import sys
import sysconfig
from pathlib import Path

from .models import DependencyPlan

STDLIB_NAMES = set(getattr(sys, "stdlib_module_names", set()))
BUILTIN_NAMES = set(sys.builtin_module_names)
COLLECT_ALL_MODULES = {"playwright"}
COPY_METADATA_MODULES = {"playwright"}


def _read_source(py_file: Path) -> str:
    for encoding in ("utf-8", "latin-1"):
        try:
            return py_file.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return py_file.read_text(encoding="utf-8", errors="ignore")


def _parse_imports(py_file: Path) -> set[str]:
    source = _read_source(py_file)
    tree = ast.parse(source, filename=str(py_file))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top:
                    imports.add(top)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                top = node.module.split(".")[0]
                if top:
                    imports.add(top)
    return imports


def _resolve_local_entry(module_name: str, script_dir: Path) -> Path | None:
    parts = module_name.split(".")
    module_file = script_dir.joinpath(*parts).with_suffix(".py")
    package_file = script_dir.joinpath(*parts, "__init__.py")
    if module_file.exists():
        return module_file
    if package_file.exists():
        return package_file
    return None


def _collect_project_imports(entry_file: Path) -> tuple[set[str], set[str], set[Path]]:
    # Walk local modules so resource-heavy imports nested in the project are also detected.
    local_modules: set[str] = set()
    external_imports: set[str] = set()
    visited_files: set[Path] = set()
    pending_files = [entry_file.resolve()]
    script_dir = entry_file.parent

    while pending_files:
        current_file = pending_files.pop()
        if current_file in visited_files:
            continue
        visited_files.add(current_file)

        try:
            current_imports = _parse_imports(current_file)
        except SyntaxError:
            continue

        for module_name in current_imports:
            local_entry = _resolve_local_entry(module_name, script_dir)
            if local_entry:
                local_modules.add(module_name)
                resolved_local_entry = local_entry.resolve()
                if resolved_local_entry not in visited_files:
                    pending_files.append(resolved_local_entry)
                continue
            external_imports.add(module_name)

    return local_modules, external_imports, visited_files


def _is_local_module(module_name: str, script_dir: Path) -> bool:
    module_file = script_dir / f"{module_name}.py"
    package_file = script_dir / module_name / "__init__.py"
    return module_file.exists() or package_file.exists()


def _is_stdlib_path(origin: str) -> bool:
    if not origin or origin in {"built-in", "frozen"}:
        return True
    try:
        stdlib_path = Path(sysconfig.get_paths()["stdlib"]).resolve()
        origin_path = Path(origin).resolve()
    except (OSError, RuntimeError, KeyError):
        return False
    if "site-packages" in origin_path.parts:
        return False
    if "dist-packages" in origin_path.parts:
        return False
    try:
        origin_path.relative_to(stdlib_path)
        return True
    except ValueError:
        return False


def _safe_find_spec(module_name: str):
    try:
        return importlib.util.find_spec(module_name)
    except Exception:
        return None


def _register_external_module(plan: DependencyPlan, module_name: str) -> None:
    plan.third_party_modules.add(module_name)
    if module_name in COLLECT_ALL_MODULES:
        plan.collect_all.add(module_name)
    if module_name in COPY_METADATA_MODULES:
        plan.copy_metadata.add(module_name)


def _add_tkinter_data(plan: DependencyPlan, base_prefix: Path) -> None:
    candidates = [
        (base_prefix / "tcl" / "tcl8.6", "tcl/tcl8.6"),
        (base_prefix / "tcl" / "tk8.6", "tk/tk8.6"),
    ]
    for source, target in candidates:
        if source.is_dir():
            plan.add_data.append((source, target))
    plan.includes_tkinter = True


def _add_playwright_data(plan: DependencyPlan) -> None:
    local_app_data = os.getenv("LOCALAPPDATA", "")
    if local_app_data:
        browsers_path = Path(local_app_data) / "ms-playwright"
        if browsers_path.is_dir():
            plan.add_data.append((browsers_path, "ms-playwright"))
    plan.includes_playwright = True
    _register_external_module(plan, "playwright")


def detect_dependencies(
    py_file: Path,
    skip_modules: set[str] | None = None,
    base_prefix: Path | None = None,
) -> DependencyPlan:
    skip = {name.strip() for name in (skip_modules or set()) if name}
    script_dir = py_file.parent
    selected_base_prefix = base_prefix or Path(sys.base_prefix)
    local_modules, imports, visited_files = _collect_project_imports(py_file)
    plan = DependencyPlan(imported_modules=imports | local_modules, local_modules=local_modules)

    if "tkinter" in imports:
        _add_tkinter_data(plan, selected_base_prefix)

    if "playwright" in imports:
        _add_playwright_data(plan)

    for module_name in sorted(imports):
        if module_name in skip:
            continue
        if module_name in BUILTIN_NAMES:
            continue
        if module_name in STDLIB_NAMES:
            continue
        if _is_local_module(module_name, script_dir):
            continue

        spec = _safe_find_spec(module_name)
        if spec is None:
            plan.warnings.append(f"No se pudo resolver el modulo '{module_name}'.")
            continue
        if spec.origin and _is_stdlib_path(spec.origin):
            continue

        _register_external_module(plan, module_name)

    if len(visited_files) > 1:
        plan.warnings.append(
            f"Analisis extendido: se revisaron {len(visited_files)} archivos locales para detectar recursos especiales."
        )

    return plan


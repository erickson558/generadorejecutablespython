from __future__ import annotations

import argparse
import sys
from pathlib import Path

from genexe.builder import BuildExecutionError, BuildValidationError, PyInstallerBuilder
from genexe.config_store import ConfigStore
from genexe.models import BuildRequest
from genexe.ui import application_root, launch_app
from genexe.version import APP_VERSION_LABEL


def _current_base_prefix(config: ConfigStore | None = None) -> Path:
    # When running from source, always prefer the interpreter that is executing the current build.
    if not getattr(sys, "frozen", False):
        return Path(sys.base_prefix)

    if config is None:
        return Path(sys.base_prefix)

    config_data = config.load()
    base_prefix_raw = config_data.real_base_prefix.strip() if config_data.real_base_prefix else ""
    base_prefix = Path(base_prefix_raw) if base_prefix_raw else Path(sys.base_prefix)
    if not base_prefix.exists():
        return Path(sys.base_prefix)
    return base_prefix


def _build_from_cli(args: argparse.Namespace) -> int:
    config_path = application_root() / "config_generador.json"
    config_store = ConfigStore(config_path)
    config = config_store.load()

    script_path = Path(args.build).expanduser().resolve()
    icon_path = None
    if args.icon:
        icon_path = Path(args.icon).expanduser().resolve()

    base_prefix = _current_base_prefix(config_store)

    request = BuildRequest(
        py_file=script_path,
        icon_file=icon_path,
        console=args.console,
        exe_name=args.name or "",
        extra_params=args.extra or "",
        skip_modules=set(config.skip_modules),
        base_prefix=base_prefix,
    )

    builder = PyInstallerBuilder()

    try:
        result = builder.build(request, logger=print)
    except (BuildValidationError, BuildExecutionError) as exc:
        print(f"ERROR: {exc}")
        return 1

    print(f"EXE generado en: {result.output_exe}")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"Generador de ejecutables .exe para scripts de Python ({APP_VERSION_LABEL})."
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"Generador de Ejecutables Python {APP_VERSION_LABEL}",
    )
    parser.add_argument(
        "--build",
        metavar="SCRIPT.py",
        help="Compila directamente el .py indicado sin abrir la interfaz grafica.",
    )
    parser.add_argument("--icon", metavar="ICONO.ico", help="Icono .ico para el ejecutable.")
    parser.add_argument("--name", metavar="NOMBRE", help="Nombre del ejecutable de salida.")
    parser.add_argument(
        "--console",
        action="store_true",
        help="Si se indica, compila con consola visible.",
    )
    parser.add_argument(
        "--extra",
        metavar="PARAMS",
        help="Parametros extra para PyInstaller. Ejemplo: \"--clean --noupx\".",
    )
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    if args.build:
        return _build_from_cli(args)

    launch_app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable

from .dependency_detector import detect_dependencies
from .models import BuildRequest, BuildResult, DependencyPlan

Logger = Callable[[str], None]


class BuildValidationError(ValueError):
    """Raised when a build request has invalid input."""


class BuildExecutionError(RuntimeError):
    """Raised when PyInstaller cannot produce the requested executable."""


class PyInstallerBuilder:
    def __init__(self, pyinstaller_bin: str | None = None) -> None:
        self._pyinstaller_bin = pyinstaller_bin or shutil.which("pyinstaller") or "pyinstaller"

    def build(self, request: BuildRequest, logger: Logger | None = None) -> BuildResult:
        self._validate_request(request)
        log = logger or (lambda _msg: None)

        start_time = time.perf_counter()
        dependency_plan = detect_dependencies(
            py_file=request.py_file,
            skip_modules=request.skip_modules,
            base_prefix=request.base_prefix,
        )
        runtime_hook = self._write_runtime_hook(dependency_plan)
        command = self._build_command(request, dependency_plan, runtime_hook)
        output_exe = request.py_file.parent / f"{request.normalized_exe_name}.exe"
        command_text = subprocess.list2cmdline(command)

        log(
            "Dependencias externas detectadas: "
            f"{', '.join(sorted(dependency_plan.third_party_modules)) or 'ninguna'}"
        )
        if dependency_plan.collect_all:
            log(f"Paquetes con recursos completos: {', '.join(sorted(dependency_plan.collect_all))}")
        if dependency_plan.copy_metadata:
            log(f"Paquetes con metadata copiada: {', '.join(sorted(dependency_plan.copy_metadata))}")
        for warning in dependency_plan.warnings:
            log(f"ADVERTENCIA: {warning}")
        log(f"Ejecutando: {command_text}")

        process: subprocess.Popen[str] | None = None
        try:
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )

            assert process.stdout is not None
            for line in process.stdout:
                log(line.rstrip())
            process.wait()
        finally:
            if runtime_hook and runtime_hook.exists():
                runtime_hook.unlink(missing_ok=True)

        if process is None:
            raise BuildExecutionError("No se pudo iniciar PyInstaller.")
        if process.returncode != 0:
            raise BuildExecutionError(
                f"PyInstaller devolvio codigo {process.returncode}. Revisa el registro para detalles."
            )
        if not output_exe.exists():
            raise BuildExecutionError(
                f"La compilacion termino sin errores, pero no se encontro: {output_exe}"
            )

        return BuildResult(
            command=command,
            output_exe=output_exe,
            duration_seconds=time.perf_counter() - start_time,
            dependency_plan=dependency_plan,
        )

    def _validate_request(self, request: BuildRequest) -> None:
        errors: list[str] = []
        if not request.py_file:
            errors.append("Debes seleccionar un archivo Python.")
        elif not request.py_file.exists():
            errors.append(f"El archivo Python no existe: {request.py_file}")
        elif request.py_file.suffix.lower() != ".py":
            errors.append("Solo se permiten archivos con extension .py.")

        if request.icon_file and not request.icon_file.exists():
            errors.append(f"El icono no existe: {request.icon_file}")
        elif request.icon_file and request.icon_file.suffix.lower() != ".ico":
            errors.append("El icono debe tener extension .ico.")

        if errors:
            raise BuildValidationError("\n".join(errors))

    def _build_command(
        self,
        request: BuildRequest,
        dependency_plan: DependencyPlan,
        runtime_hook: Path | None,
    ) -> list[str]:
        command = [
            self._pyinstaller_bin,
            "--noconfirm",
            "--onefile",
            "--console" if request.console else "--windowed",
            "--name",
            request.normalized_exe_name,
            "--distpath",
            str(request.py_file.parent),
            "--specpath",
            str(request.py_file.parent),
            "--workpath",
            str(request.py_file.parent / "build" / request.normalized_exe_name),
        ]

        if request.icon_file:
            command.extend(["--icon", str(request.icon_file)])

        for search_path in dependency_plan.search_paths:
            command.extend(["--paths", str(search_path)])

        for module_name in sorted(dependency_plan.collect_all):
            command.extend(["--collect-all", module_name])

        for module_name in sorted(dependency_plan.hidden_imports):
            command.extend(["--hidden-import", module_name])

        for module_name in sorted(dependency_plan.copy_metadata):
            command.extend(["--copy-metadata", module_name])

        for source_path, target_path in dependency_plan.add_data:
            command.append(f"--add-data={source_path}{os.pathsep}{target_path}")

        if runtime_hook:
            command.extend(["--runtime-hook", str(runtime_hook)])

        command.extend(self._split_extra_params(request.extra_params))
        command.append(str(request.py_file))
        return command

    def _split_extra_params(self, extra_params: str) -> list[str]:
        cleaned = extra_params.strip()
        if not cleaned:
            return []
        try:
            return shlex.split(cleaned, posix=False)
        except ValueError as exc:
            raise BuildValidationError(f"Parametros extra invalidos: {exc}") from exc

    def _write_runtime_hook(self, plan: DependencyPlan) -> Path | None:
        if not plan.includes_tkinter and not plan.includes_playwright:
            return None

        lines = [
            "import os",
            "import sys",
            "",
            "if getattr(sys, 'frozen', False):",
            "    base = getattr(sys, '_MEIPASS', '')",
        ]

        if plan.includes_tkinter:
            lines.extend(
                [
                    "    os.environ['TCL_LIBRARY'] = os.path.join(base, 'tcl', 'tcl8.6')",
                    "    os.environ['TK_LIBRARY'] = os.path.join(base, 'tcl', 'tk8.6')",
                ]
            )
        if plan.includes_playwright:
            lines.append(
                "    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(base, 'ms-playwright')"
            )

        hook_code = "\n".join(lines) + "\n"
        handle, hook_name = tempfile.mkstemp(prefix="genexe_hook_", suffix=".py")
        with os.fdopen(handle, "w", encoding="utf-8") as hook_file:
            hook_file.write(hook_code)
        return Path(hook_name)


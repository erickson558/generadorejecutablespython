from __future__ import annotations

import datetime as dt
import queue
import re
import threading
import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk
from tkinter.scrolledtext import ScrolledText

from .builder import BuildExecutionError, BuildValidationError, PyInstallerBuilder
from .config_store import ConfigStore
from .i18n import TranslationCatalog
from .models import BuildRequest, BuildResult
from .version import APP_VERSION_LABEL

DONATE_URL = "https://www.paypal.com/donate/?hosted_button_id=ZABFRXC2P3JQN"
WINDOW_GEOMETRY_PATTERN = re.compile(r"^(?P<width>\d+)x(?P<height>\d+)(?P<x>[+-]\d+)(?P<y>[+-]\d+)$")
MIN_WINDOW_WIDTH = 820
MIN_WINDOW_HEIGHT = 760


def application_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


class ExecutableGeneratorApp(tk.Tk):
    def __init__(self, config_file: Path | None = None) -> None:
        super().__init__()
        self.root_dir = application_root()
        self.config_store = ConfigStore(config_file or self.root_dir / "config_generador.json")
        self.config_data = self.config_store.load()
        self.builder = PyInstallerBuilder()
        self.translations = TranslationCatalog(self.root_dir / "genexe" / "locales")
        self.translations.set_language(self.config_data.language)

        self.title(self._window_title())
        # Keep a minimum usable size so the lower controls remain reachable.
        self.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self.configure(bg="#F7F7F7")
        self._configure_styles()
        self._apply_window_icon()

        self.log_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.log_file = self.root_dir / f"log_genexe{dt.datetime.now():%Y%m%d_%H%M%S}.log"
        self.start_time: dt.datetime | None = None
        self.is_building = False
        self.current_message = self._text("status_ready")
        self.version = max(1, int(self.config_data.version))
        self._status_timer_id: str | None = None
        self._geometry_save_job: str | None = None
        self.language_choices = self.translations.available_languages()
        self.language_name_to_code = {label: code for code, label in self.language_choices.items()}

        # Tk variables keep UI state synced while widgets are rebuilt or translated.
        self.py_file = tk.StringVar(value=self.config_data.py_file)
        self.icon_file = tk.StringVar(value=self.config_data.icon_file)
        self.console_opt = tk.BooleanVar(value=self.config_data.console_option)
        self.extra_params = tk.StringVar(value=self.config_data.extra_params)
        self.exe_name = tk.StringVar(value=self.config_data.exe_title)
        self.language_var = tk.StringVar(value=self.language_choices.get(self.translations.language, "es"))

        self._build_ui()
        self._restore_window_geometry()
        self.bind("<Configure>", self._schedule_geometry_save)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._refresh_status(log_it=False)
        self.after(150, self._flush_events)

    def _text(self, key: str, **kwargs: object) -> str:
        return self.translations.text(key, **kwargs)

    def _window_title(self) -> str:
        return f"{self._text('window_title')} {APP_VERSION_LABEL}"

    def _apply_window_icon(self) -> None:
        # Reuse the ico in the project root when the app itself is compiled or run locally.
        icon_path = self.root_dir / "generadorejecutables.ico"
        if icon_path.exists():
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#F7F7F7")
        style.configure("TLabel", background="#F7F7F7", foreground="#333333", font=("Segoe UI", 10))
        style.configure("TButton", foreground="#222222", font=("Segoe UI", 9, "bold"))
        style.configure("Subtitle.TLabel", background="#F7F7F7", foreground="#555555", font=("Segoe UI", 10))
        style.configure(
            "Accent.Horizontal.TProgressbar",
            foreground="#007ACC",
            background="#007ACC",
            thickness=18,
        )

    def _build_ui(self) -> None:
        self.widgets: dict[str, tk.Widget] = {}

        canvas = tk.Canvas(self, bg="#F7F7F7", highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)

        container = ttk.Frame(canvas, style="TFrame")
        container_window = canvas.create_window((0, 0), window=container, anchor="nw")
        container.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        # Keep the inner content stretched to the visible width so fields do not get clipped.
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(container_window, width=max(event.width - 4, MIN_WINDOW_WIDTH)),
        )

        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.widgets["header_title"] = ttk.Label(
            container,
            text=self._text("header_title"),
            foreground="#007ACC",
            font=("Segoe UI", 18, "bold"),
        )
        self.widgets["header_title"].pack(pady=(12, 4))

        self.widgets["header_subtitle"] = ttk.Label(
            container,
            text=self._text("header_subtitle"),
            style="Subtitle.TLabel",
            wraplength=720,
            justify="center",
        )
        self.widgets["header_subtitle"].pack(padx=16, pady=(0, 10))

        language_frame = ttk.LabelFrame(container, text=self._text("language_group"), padding=10)
        language_frame.pack(fill="x", pady=5)
        self.widgets["language_frame"] = language_frame
        self.widgets["language_label"] = ttk.Label(language_frame, text=self._text("language_label"))
        self.widgets["language_label"].grid(row=0, column=0, sticky="w")
        self.language_combo = ttk.Combobox(
            language_frame,
            textvariable=self.language_var,
            values=list(self.language_choices.values()),
            state="readonly",
            width=22,
        )
        self.language_combo.grid(row=0, column=1, padx=6, sticky="w")
        self.language_combo.bind("<<ComboboxSelected>>", self._change_language)

        files_frame = ttk.LabelFrame(container, text=self._text("files_group"), padding=10)
        files_frame.pack(fill="x", pady=5)
        self.widgets["files_frame"] = files_frame
        self.widgets["py_file_label"] = ttk.Label(files_frame, text=self._text("py_file_label"))
        self.widgets["py_file_label"].grid(row=0, column=0, sticky="w")
        ttk.Entry(files_frame, textvariable=self.py_file, width=58).grid(row=0, column=1, padx=6)
        self.widgets["browse_py_button"] = ttk.Button(
            files_frame, text=self._text("browse_button"), command=self._browse_py
        )
        self.widgets["browse_py_button"].grid(row=0, column=2)
        self.widgets["icon_file_label"] = ttk.Label(files_frame, text=self._text("icon_file_label"))
        self.widgets["icon_file_label"].grid(row=1, column=0, sticky="w")
        ttk.Entry(files_frame, textvariable=self.icon_file, width=58).grid(row=1, column=1, padx=6)
        self.widgets["browse_icon_button"] = ttk.Button(
            files_frame, text=self._text("browse_button"), command=self._browse_icon
        )
        self.widgets["browse_icon_button"].grid(row=1, column=2)

        options_frame = ttk.LabelFrame(container, text=self._text("options_group"), padding=10)
        options_frame.pack(fill="x", pady=5)
        self.widgets["options_frame"] = options_frame
        self.widgets["console_option"] = ttk.Checkbutton(
            options_frame, text=self._text("console_option"), variable=self.console_opt
        )
        self.widgets["console_option"].grid(
            row=0, column=0, sticky="w"
        )
        self.widgets["exe_name_label"] = ttk.Label(options_frame, text=self._text("exe_name_label"))
        self.widgets["exe_name_label"].grid(row=0, column=1, sticky="e", padx=(16, 4))
        ttk.Entry(options_frame, textvariable=self.exe_name, width=28).grid(row=0, column=2, sticky="w")

        extra_frame = ttk.LabelFrame(container, text=self._text("extra_group"), padding=10)
        extra_frame.pack(fill="x", pady=5)
        self.widgets["extra_frame"] = extra_frame
        ttk.Entry(extra_frame, textvariable=self.extra_params, width=80).pack(fill="x")

        buttons_frame = ttk.LabelFrame(container, text=self._text("buttons_group"), padding=10)
        buttons_frame.pack(fill="x", pady=8)
        self.widgets["buttons_frame"] = buttons_frame
        self.build_button = ttk.Button(buttons_frame, text=self._text("build_button"), command=self._start_build)
        self.build_button.pack(side="left", padx=5)
        self.widgets["save_button"] = ttk.Button(
            buttons_frame, text=self._text("save_button"), command=self._save_config
        )
        self.widgets["save_button"].pack(side="left", padx=5)
        self.widgets["donate_button"] = ttk.Button(
            buttons_frame, text=self._text("donate_button"), command=self._open_donation_link
        )
        self.widgets["donate_button"].pack(side="left", padx=5)
        self.widgets["exit_button"] = ttk.Button(
            buttons_frame, text=self._text("exit_button"), command=self._on_close
        )
        self.widgets["exit_button"].pack(side="left", padx=5)

        self.progress = ttk.Progressbar(
            container, style="Accent.Horizontal.TProgressbar", mode="indeterminate"
        )
        self.progress.pack(fill="x", padx=16, pady=8)

        log_frame = ttk.LabelFrame(container, text=self._text("log_group"), padding=10)
        log_frame.pack(fill="both", expand=True, pady=5)
        self.widgets["log_frame"] = log_frame
        self.log_text = ScrolledText(log_frame, height=14, font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True)

        status_frame = ttk.LabelFrame(container, text=self._text("status_group"), padding=10)
        status_frame.pack(fill="x", pady=5)
        self.widgets["status_frame"] = status_frame
        self.status_text = ScrolledText(status_frame, height=2, font=("Segoe UI", 11, "bold"))
        self.status_text.configure(state="disabled")
        self.status_text.pack(fill="x")

    def _change_language(self, _event: object | None = None) -> None:
        selected_name = self.language_var.get().strip()
        selected_language = self.language_name_to_code.get(selected_name, "es")
        self.translations.set_language(selected_language)
        self.config_data.language = selected_language
        self._persist_config()
        self._apply_translations()
        self._refresh_status(self._text("status_language_changed"))

    def _apply_translations(self) -> None:
        # Update captions in place so the current build state and log are preserved.
        self.title(self._window_title())
        self.language_choices = self.translations.available_languages()
        self.language_name_to_code = {label: code for code, label in self.language_choices.items()}
        self.language_combo.configure(values=list(self.language_choices.values()))
        self.language_var.set(self.language_choices.get(self.translations.language, self.translations.language))

        cast_frame = lambda name: self.widgets[name]
        cast_frame("language_frame").configure(text=self._text("language_group"))
        cast_frame("files_frame").configure(text=self._text("files_group"))
        cast_frame("options_frame").configure(text=self._text("options_group"))
        cast_frame("extra_frame").configure(text=self._text("extra_group"))
        cast_frame("buttons_frame").configure(text=self._text("buttons_group"))
        cast_frame("log_frame").configure(text=self._text("log_group"))
        cast_frame("status_frame").configure(text=self._text("status_group"))

        self.widgets["header_title"].configure(text=self._text("header_title"))
        self.widgets["header_subtitle"].configure(text=self._text("header_subtitle"))
        self.widgets["language_label"].configure(text=self._text("language_label"))
        self.widgets["py_file_label"].configure(text=self._text("py_file_label"))
        self.widgets["icon_file_label"].configure(text=self._text("icon_file_label"))
        self.widgets["browse_py_button"].configure(text=self._text("browse_button"))
        self.widgets["browse_icon_button"].configure(text=self._text("browse_button"))
        self.widgets["console_option"].configure(text=self._text("console_option"))
        self.widgets["exe_name_label"].configure(text=self._text("exe_name_label"))
        self.build_button.configure(text=self._text("build_button"))
        self.widgets["save_button"].configure(text=self._text("save_button"))
        self.widgets["donate_button"].configure(text=self._text("donate_button"))
        self.widgets["exit_button"].configure(text=self._text("exit_button"))

    def _detect_default_icon(self, py_path: Path) -> Path | None:
        # Prefer an icon with the same stem as the selected script to keep behavior predictable.
        if not py_path.exists():
            return None
        candidate = py_path.with_suffix(".ico")
        if candidate.exists():
            return candidate
        return None

    def _restore_window_geometry(self) -> None:
        # Restore the previous size and position, but keep the window visible if the screen layout changed.
        raw_geometry = self.config_data.window_geometry.strip() if self.config_data.window_geometry else ""
        geometry_match = WINDOW_GEOMETRY_PATTERN.match(raw_geometry)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        if geometry_match:
            width = max(int(geometry_match.group("width")), MIN_WINDOW_WIDTH)
            height = max(int(geometry_match.group("height")), MIN_WINDOW_HEIGHT)
            x_pos = int(geometry_match.group("x"))
            y_pos = int(geometry_match.group("y"))

            max_x = max(screen_width - width, 0)
            max_y = max(screen_height - height, 0)
            clamped_x = min(max(x_pos, 0), max_x)
            clamped_y = min(max(y_pos, 0), max_y)
            self.geometry(f"{width}x{height}+{clamped_x}+{clamped_y}")
            return

        default_width = max(MIN_WINDOW_WIDTH, 900)
        default_height = max(MIN_WINDOW_HEIGHT, 820)
        center_x = max((screen_width - default_width) // 2, 0)
        center_y = max((screen_height - default_height) // 2, 0)
        self.geometry(f"{default_width}x{default_height}+{center_x}+{center_y}")

    def _schedule_geometry_save(self, event: tk.Event[tk.Misc]) -> None:
        # Only persist top-level window geometry changes; child widget reflows should be ignored.
        if event.widget is not self:
            return
        if self._geometry_save_job:
            self.after_cancel(self._geometry_save_job)
        self._geometry_save_job = self.after(250, self._persist_geometry)

    def _persist_geometry(self) -> None:
        self._geometry_save_job = None
        self.config_data.window_geometry = self.geometry()
        self.config_store.save(self.config_data)

    def _browse_py(self) -> None:
        selected = filedialog.askopenfilename(filetypes=[("Python", "*.py")])
        if selected:
            selected_path = Path(selected)
            self.py_file.set(selected)
            self.exe_name.set(selected_path.stem)
            if not self.icon_file.get().strip():
                auto_icon = self._detect_default_icon(selected_path)
                if auto_icon:
                    self.icon_file.set(str(auto_icon))
                    self._append_log(self._text("auto_icon_log", icon=auto_icon))

    def _browse_icon(self) -> None:
        selected = filedialog.askopenfilename(filetypes=[("Icon", "*.ico")])
        if selected:
            self.icon_file.set(selected)

    def _persist_config(self) -> None:
        # Persist current form state and last visible window placement.
        self.config_data.py_file = self.py_file.get().strip()
        self.config_data.icon_file = self.icon_file.get().strip()
        self.config_data.console_option = self.console_opt.get()
        self.config_data.extra_params = self.extra_params.get()
        self.config_data.exe_title = self.exe_name.get().strip()
        self.config_data.language = self.translations.language
        self.config_data.version = self.version
        self.config_data.window_geometry = self.geometry()
        self.config_data.real_base_prefix = self.config_data.real_base_prefix or sys.base_prefix
        self.config_store.save(self.config_data)

    def _current_base_prefix(self) -> Path:
        # When running from source, prefer the current interpreter over stale config values.
        if not getattr(sys, "frozen", False):
            return Path(sys.base_prefix)

        base_prefix_raw = self.config_data.real_base_prefix.strip() if self.config_data.real_base_prefix else ""
        base_prefix = Path(base_prefix_raw) if base_prefix_raw else Path(sys.base_prefix)
        if not base_prefix.exists():
            return Path(sys.base_prefix)
        return base_prefix

    def _save_config(self) -> None:
        self._persist_config()
        self._refresh_status(self._text("status_config_saved"))

    def _refresh_status(self, message: str | None = None, log_it: bool = True) -> None:
        if message:
            self.current_message = message
            if log_it:
                self._append_log(message)

        elapsed = "00:00:00"
        if self.start_time:
            elapsed = str(dt.datetime.now() - self.start_time).split(".", maxsplit=1)[0]
        status_line = self._text(
            "status_line", version=self.version, message=self.current_message, elapsed=elapsed
        )
        self.status_text.configure(state="normal")
        self.status_text.delete("1.0", "end")
        self.status_text.insert("end", status_line)
        self.status_text.configure(state="disabled")

        if self.is_building:
            if self._status_timer_id:
                self.after_cancel(self._status_timer_id)
            self._status_timer_id = self.after(1000, self._refresh_status)

    def _append_log(self, message: str) -> None:
        timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        self.log_text.insert("end", log_line)
        self.log_text.see("end")
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        with self.log_file.open("a", encoding="utf-8") as stream:
            stream.write(log_line)

    def _build_request(self) -> BuildRequest:
        py_path = Path(self.py_file.get().strip())
        icon_raw = self.icon_file.get().strip()
        icon_path = Path(icon_raw) if icon_raw else self._detect_default_icon(py_path)
        base_prefix = self._current_base_prefix()

        return BuildRequest(
            py_file=py_path,
            icon_file=icon_path,
            console=self.console_opt.get(),
            exe_name=self.exe_name.get().strip(),
            extra_params=self.extra_params.get(),
            skip_modules=set(self.config_data.skip_modules),
            base_prefix=base_prefix,
        )

    def _start_build(self) -> None:
        if self.is_building:
            return

        self.is_building = True
        self.start_time = dt.datetime.now()
        self.current_message = self._text("status_build_starting")
        self.build_button.configure(state="disabled")
        self.progress.start(12)
        self._refresh_status(log_it=False)

        worker = threading.Thread(target=self._run_build, daemon=True)
        worker.start()

    def _run_build(self) -> None:
        try:
            request = self._build_request()
            result = self.builder.build(request=request, logger=self._thread_log)
            self.log_queue.put(("build_ok", result))
        except (BuildValidationError, BuildExecutionError) as exc:
            self.log_queue.put(("build_error", str(exc)))
        except Exception as exc:  # pragma: no cover - defensive guard for GUI thread
            self.log_queue.put(("build_error", f"Error inesperado: {exc}"))

    def _thread_log(self, message: str) -> None:
        self.log_queue.put(("log", message))

    def _on_build_success(self, result: BuildResult) -> None:
        self.version += 1
        self.config_data.version = self.version
        self._persist_config()

        dependency_summary = ", ".join(sorted(result.dependency_plan.third_party_modules))
        if not dependency_summary:
            dependency_summary = self._text("no_dependencies")
        self._append_log(self._text("dependencies_summary", modules=dependency_summary))

        duration_text = f"{result.duration_seconds:.1f}s"
        self._refresh_status(
            self._text("status_build_complete", duration=duration_text, output=result.output_exe)
        )

    def _on_build_error(self, error: str) -> None:
        self._append_log(f"ERROR: {error}")
        self._refresh_status(self._text("status_build_error"), log_it=False)

    def _finish_build(self) -> None:
        self.is_building = False
        self.progress.stop()
        self.build_button.configure(state="normal")
        if self._status_timer_id:
            self.after_cancel(self._status_timer_id)
            self._status_timer_id = None

    def _open_donation_link(self) -> None:
        webbrowser.open(DONATE_URL)
        self._refresh_status(self._text("status_donate_opened"))

    def _on_close(self) -> None:
        self._persist_config()
        self.destroy()

    def _flush_events(self) -> None:
        while True:
            try:
                kind, payload = self.log_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "log":
                self._append_log(str(payload))
            elif kind == "build_ok":
                self._on_build_success(payload)  # type: ignore[arg-type]
                self._finish_build()
            elif kind == "build_error":
                self._on_build_error(str(payload))
                self._finish_build()

        self.after(150, self._flush_events)


def launch_app() -> None:
    app = ExecutableGeneratorApp()
    app.mainloop()


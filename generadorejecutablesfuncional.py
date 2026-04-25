import sys
import os
import sysconfig
import json
import tkinter as tk
from tkinter import ttk, filedialog
from tkinter.scrolledtext import ScrolledText
import subprocess
import datetime
import threading
import ast
import shutil
import tempfile

CONFIG_FILE = "config_generador.json"
HOOK_FILENAME = "hook_playwright_env.py"


def _write_runtime_hook():
    hook_code = '''import sys, os
if getattr(sys, 'frozen', False):
    base = sys._MEIPASS
    # rutas TCL/TK
    os.environ['TCL_LIBRARY'] = os.path.join(base, 'tcl', 'tcl8.6')
    os.environ['TK_LIBRARY']  = os.path.join(base, 'tcl', 'tk8.6')
    # apuntar Playwright al ms-playwright íntegro
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = os.path.join(base, 'ms-playwright')
'''
    tmpdir = tempfile.gettempdir()
    hook_path = os.path.join(tmpdir, HOOK_FILENAME)
    with open(hook_path, 'w', encoding='utf-8') as f:
        f.write(hook_code)
    return hook_path


def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


def save_config_to_file(config):
    with open(CONFIG_FILE, "w", encoding='utf-8') as f:
        json.dump(config, f, indent=4)


config = load_config()

# —————— Ajuste TCL/TK al estar congelado ——————
if getattr(sys, 'frozen', False):
    real_base_prefix = config.get("real_base_prefix") or sys._MEIPASS
    os.environ['TCL_LIBRARY'] = os.path.join(real_base_prefix, 'tcl', 'tcl8.6')
    os.environ['TK_LIBRARY']  = os.path.join(real_base_prefix, 'tcl', 'tk8.6')
else:
    if "real_base_prefix" not in config:
        config["real_base_prefix"] = sys.base_prefix
        save_config_to_file(config)
    real_base_prefix = sys.base_prefix


REAL_STD_LIB = sysconfig.get_path("stdlib", vars={"base": real_base_prefix})
# Extender skip a módulos de stdlib cargados desde zip
default_skip = config.get("skip_modules", [
    "json", "datetime", "os", "subprocess", "threading", "shlex", "ast", "sys",
    "logging", "traceback", "re", "csv", "zipfile", "glob", "shutil"
])
SKIP_MODULES = set(default_skip)


def detect_dependencies(py_file):
    deps = []
    try:
        src = open(py_file, 'r', encoding='utf-8').read()
        tree = ast.parse(src)
    except Exception as e:
        print("Error al analizar:", e)
        return deps

    imports = {
        n.names[0].name.split('.')[0]
        for n in ast.walk(tree) if isinstance(n, ast.Import)
        for _ in n.names
    } | {
        n.module.split('.')[0]
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module
    }

    # tkinter → tcl/tk
    if 'tkinter' in imports:
        for sub in [('tcl','tcl8.6'),('tk','tk8.6')]:
            p = os.path.join(real_base_prefix, 'tcl', sub[1])
            if os.path.isdir(p):
                deps.append((p, os.path.join(sub[0], sub[1])))
        imports.discard('tkinter')

    # Playwright → driver + ms-playwright completo
    if 'playwright' in imports:
        try:
            import playwright._driver as pld
            deps.append((os.path.dirname(pld.__file__), os.path.join('playwright','_driver')))
        except ImportError:
            pass

        ms_root = os.path.join(os.environ.get('USERPROFILE',''),
                               'AppData', 'Local', 'ms-playwright')
        if os.path.isdir(ms_root):
            deps.append((ms_root, 'ms-playwright'))

        imports.discard('playwright')

    # resto de módulos externos
    builtins = set(sys.builtin_module_names)
    for m in imports:
        if m in builtins or m in SKIP_MODULES:
            continue
        try:
            mod = __import__(m)
            mod_file = getattr(mod, '__file__', None)
            if not mod_file:
                continue
            # Saltar stdlib en base_library.zip o directorio stdlib
            if '.zip' in mod_file or REAL_STD_LIB in mod_file:
                continue
            deps.append((os.path.dirname(mod_file), m))
        except:
            pass

    return deps


class ExecutableGeneratorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Compilador de Python a .EXE")
        self.geometry("800x900")
        self.bg, self.fg, self.accent = '#F7F7F7', '#333333', '#007ACC'
        s = ttk.Style(self); s.theme_use('clam')
        s.configure('TFrame', background=self.bg)
        s.configure('TLabel', background=self.bg, foreground=self.fg, font=('Segoe UI',10))
        s.configure('TButton', font=('Segoe UI',9,'bold'), foreground=self.fg)
        s.configure('Accent.Horizontal.TProgressbar', foreground=self.accent,
                    background=self.accent, thickness=20)
        self.configure(bg=self.bg)

        self.config_data = config
        self.logfile = f"log_genexe{datetime.datetime.now():%Y%m%d_%H%M%S}.log"
        self.py_file = tk.StringVar(value=self.config_data.get('py_file',''))
        self.icon_file = tk.StringVar(value=self.config_data.get('icon_file',''))
        self.console_opt = tk.BooleanVar(value=self.config_data.get('console_option', False))
        self.extra = tk.StringVar(value=self.config_data.get('extra_params',''))
        self.exe_name = tk.StringVar(value=self.config_data.get('exe_title',''))
        self.version = self.config_data.get('version', 1)
        self.start_time = None
        self.exe_running = False
        self.curr_msg = ''
        self.pyinstaller = shutil.which('pyinstaller') or 'pyinstaller'

        self._build_ui()
        self._update_timer()
        self._update_status('Listo', log_it=False)

    def _build_ui(self):
        canvas = tk.Canvas(self, bg=self.bg, highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        frame = ttk.Frame(canvas, style='TFrame')
        canvas.create_window((0,0), window=frame, anchor='nw')
        frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')

        ttk.Label(frame, text='Generador de EXE',
                  font=('Segoe UI',18,'bold'), foreground=self.accent).pack(pady=10)

        # Archivos
        f1 = ttk.LabelFrame(frame, text='Archivos de entrada', padding=10)
        f1.pack(fill='x', pady=5)
        ttk.Label(f1, text='Archivo .py:').grid(row=0, column=0, sticky='w')
        ttk.Entry(f1, textvariable=self.py_file, width=50).grid(row=0, column=1, padx=5)
        ttk.Button(f1, text='Buscar', command=self._buscar_py).grid(row=0, column=2)
        ttk.Label(f1, text='Icono (.ico):').grid(row=1, column=0, sticky='w')
        ttk.Entry(f1, textvariable=self.icon_file, width=50).grid(row=1, column=1, padx=5)
        ttk.Button(f1, text='Buscar', command=self._buscar_ico).grid(row=1, column=2)

        # Opciones
        f2 = ttk.LabelFrame(frame, text='Opciones de compilación', padding=10)
        f2.pack(fill='x', pady=5)
        ttk.Checkbutton(f2, text='Mostrar consola',
                        variable=self.console_opt).grid(row=0, column=0, sticky='w')
        ttk.Label(f2, text='Título EXE:').grid(row=0, column=1, sticky='e')
        ttk.Entry(f2, textvariable=self.exe_name,
                  width=25).grid(row=0, column=2, sticky='w')

        # Extra
        f3 = ttk.LabelFrame(frame, text='Parámetros extra', padding=10)
        f3.pack(fill='x', pady=5)
        ttk.Entry(f3, textvariable=self.extra, width=60).pack()

        # Botones
        bf = ttk.Frame(frame); bf.pack(pady=10)
        self.btn = ttk.Button(bf, text='Crear EXE', command=self._start_build)
        self.btn.pack(side='left', padx=5)
        ttk.Button(bf, text='Guardar Config', command=self._save_config).pack(side='left', padx=5)
        ttk.Button(bf, text='Salir', command=self.quit).pack(side='left')

        # Progreso, log y estado
        self.prog = ttk.Progressbar(frame, style='Accent.Horizontal.TProgressbar',
                                    mode='determinate', maximum=100)
        self.prog.pack(fill='x', padx=20, pady=10)
        lgf = ttk.LabelFrame(frame, text='Registro', padding=10)
        lgf.pack(fill='both', expand=True, pady=5)
        self.logtxt = ScrolledText(lgf, height=10, font=('Consolas',9))
        self.logtxt.pack(fill='both', expand=True)
        stf = ttk.LabelFrame(frame, text='Estado', padding=10)
        stf.pack(fill='x', pady=5)
        self.statustxt = ScrolledText(stf, height=2, font=('Segoe UI',11,'bold'))
        self.statustxt.configure(state='disabled'); self.statustxt.pack(fill='x')

    def _buscar_py(self):
        f = filedialog.askopenfilename(filetypes=[('Python','*.py')])
        if f:
            self.py_file.set(f)
            self.exe_name.set(os.path.splitext(os.path.basename(f))[0])

    def _buscar_ico(self):
        f = filedialog.askopenfilename(filetypes=[('Icon','*.ico')])
        if f:
            self.icon_file.set(f)

    def _save_config(self):
        self.config_data.update({
            'py_file': self.py_file.get(),
            'icon_file': self.icon_file.get(),
            'console_option': self.console_opt.get(),
            'extra_params': self.extra.get(),
            'exe_title': self.exe_name.get(),
            'version': self.version,
            'skip_modules': list(SKIP_MODULES),
            'real_base_prefix': real_base_prefix
        })
        save_config_to_file(self.config_data)
        self._log('Configuración guardada')
        self._update_status('Configuración guardada', log_it=False)

    def _update_status(self, msg, log_it=True):
        self.curr_msg = msg
        self._update_timer()
        if log_it:
            self._log(msg)

    def _update_timer(self):
        elapsed = (str(datetime.datetime.now() - self.start_time).split('.')[0]
                   if self.start_time else '00:00:00')
        status = f"Versión: v{self.version} | {self.curr_msg} | Tiempo: {elapsed}"
        self.statustxt.configure(state='normal')
        self.statustxt.delete('1.0', 'end')
        self.statustxt.insert('end', status)
        self.statustxt.configure(state='disabled')
        if self.exe_running:
            self.after(1000, self._update_timer)

    def _log(self, msg):
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        line = f"[{ts}] {msg}\n"
        self.logtxt.insert('end', line); self.logtxt.see('end')
        with open(self.logfile, 'a', encoding='utf-8') as f:
            f.write(line)

    def _start_build(self):
        if self.exe_running: return
        self.exe_running = True
        self.btn.config(state='disabled')
        self.start_time = datetime.datetime.now()
        self.prog['value'] = 0
        self._update_status('Iniciando compilación')
        threading.Thread(target=self._build_exe, daemon=True).start()

    def _build_exe(self):
        try:
            hook = _write_runtime_hook()
            cmd = [
                shutil.which('pyinstaller') or 'pyinstaller',
                '--onefile',
                '--windowed' if not self.console_opt.get() else '--console',
                f"--name={self.exe_name.get().strip() or os.path.splitext(os.path.basename(self.py_file.get()))[0]}",
                f"--runtime-hook={hook}"
            ]
            if self.icon_file.get():
                cmd += ['--icon', self.icon_file.get()]

            # Aquí filtramos src vacíos o inexistentes
            for src, dst in detect_dependencies(self.py_file.get()):
                if src and os.path.exists(src):
                    cmd.append(f"--add-data={src}{os.pathsep}{dst}")

            cmd += ['--distpath', os.path.dirname(self.py_file.get()), self.py_file.get()]

            self._log("Ejecutando: " + " ".join(cmd))
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True,
                                    creationflags=creationflags)
            for line in proc.stdout:
                self._log(line.strip())
            proc.wait()

            self.version += 1
            self.config_data['version'] = self.version
            save_config_to_file(self.config_data)
            self._update_status('Compilación completada')
        except Exception as e:
            self._log('ERROR: ' + str(e))
            self._update_status('Error durante compilación')
        finally:
            self.exe_running = False
            self.btn.config(state='normal')


if __name__ == '__main__':
    app = ExecutableGeneratorApp()
    app.mainloop()

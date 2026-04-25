# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['D:/OneDrive/Regional/1 pendientes para analisis/proyectospython/transferenciabacacuentaBAC/transferenciabacbi.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tcl8.6', 'tcl\\tcl8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tk8.6', 'tk\\tk8.6'), ('C:\\Users\\erickson\\AppData\\Local\\ms-playwright', 'ms-playwright'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI7737962\\base_library.zip', 'traceback'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI7737962\\base_library.zip\\re', 're')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=['C:\\Users\\erickson\\AppData\\Local\\Temp\\hook_playwright_env.py'],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='transferenciaacuentaBAC',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['D:\\OneDrive\\Regional\\1 pendientes para analisis\\proyectospython\\transferenciabacacuentaBAC\\transferenciabacbi.ico'],
)

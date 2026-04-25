# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['D:/OneDrive/Regional/1 pendientes para analisis/proyectospython/DumpLuisamascorreo/dumpluisamascorreo.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tcl8.6', 'tcl\\tcl8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tk8.6', 'tk\\tk8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI3077402', 'shutil'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI3077402', 'glob'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI3077402', 'csv')],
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
    name='dumpluisamascorreo',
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
    icon=['D:\\OneDrive\\Regional\\1 pendientes para analisis\\proyectospython\\DumpLuisamascorreo\\enviar_correo.ico'],
)

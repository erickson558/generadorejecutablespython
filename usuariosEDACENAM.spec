# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:/Users/erickson/Downloads/proyectousuariosEDA/usuariosEDACENAM.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tcl8.6', 'tcl\\tcl8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tk8.6', 'tk\\tk8.6'), ('C:\\Users\\erickson\\AppData\\Roaming\\Python\\Python313\\site-packages\\pandas', 'pandas'), ('C:\\Users\\erickson\\AppData\\Roaming\\Python\\Python313\\site-packages\\selenium', 'selenium'), ('C:\\Users\\erickson\\AppData\\Roaming\\Python\\Python313\\site-packages\\pywin32_system32', 'pythoncom'), ('C:\\Users\\erickson\\AppData\\Roaming\\Python\\Python313\\site-packages\\win32com', 'win32com')],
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
    name='usuariosEDACENAM',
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
    icon=['C:\\Users\\erickson\\Downloads\\proyectousuariosEDA\\usuariosEDACENAM.ico'],
)

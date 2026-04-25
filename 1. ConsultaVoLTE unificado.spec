# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['D:/OneDrive/Regional/1 pendientes para analisis/proyectospython/consulta carga de volte SV/consolidar consulta elementos de RED movil SV/1. ConsultaVoLTE unificado.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tcl8.6', 'tcl\\tcl8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Programs\\Python\\Python313\\tcl\\tk8.6', 'tk\\tk8.6'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI325242', 'shutil'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI325242', 'glob'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI325242', 'gzip'), ('C:\\Users\\erickson\\AppData\\Local\\Temp\\_MEI325242', 'csv')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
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
    name='1. ConsultaVoLTE unificado',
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
    icon=['D:\\OneDrive\\Regional\\1 pendientes para analisis\\proyectospython\\consulta carga de volte SV\\consolidar consulta elementos de RED movil SV\\1. ConsultaVoLTE unificado.ico'],
)

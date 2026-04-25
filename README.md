# Generador de Ejecutables Python

Version actual: V1.1.0

Aplicacion de escritorio para compilar scripts Python a `.exe` usando PyInstaller, con deteccion automatica de dependencias locales, soporte multiidioma y uso del icono `.ico` del proyecto objetivo.

## Caracteristicas principales

1. Compilacion desde GUI o CLI.
2. Salida del `.exe` en la misma carpeta del `.py` objetivo.
3. Uso del `.ico` elegido por el usuario o autodeteccion del icono con el mismo nombre base.
4. Deteccion de paquetes locales del proyecto para reducir la necesidad de parametros manuales.
5. Soporte de idioma en espanol e ingles.
6. Boton de donacion `Comprame una cerveza` integrado en la GUI.
7. Persistencia de tamano y posicion de la ventana.

## Compilar el generador

```powershell
pyinstaller --noconfirm --onefile --windowed --icon generadorejecutables.ico generadorejecutables.py
```

## Archivos principales

1. `generadorejecutables.py`: punto de entrada.
2. `genexe/ui.py`: interfaz grafica.
3. `genexe/builder.py`: integracion con PyInstaller.
4. `genexe/dependency_detector.py`: deteccion de dependencias y rutas locales.
5. `genexe/version.py`: version semantica de la aplicacion.
# Generador de Ejecutables Python - Mejora para proyectos python 2

Version actual: V1.1.0

## 1. Analisis del proyecto

### Que hace actualmente

El proyecto permite seleccionar un archivo `.py`, un icono `.ico` y parametros extra para compilar un ejecutable `.exe` usando PyInstaller.

Tambien permite ejecutar la compilacion desde linea de comandos sin abrir la interfaz grafica.

La aplicacion ya tenia una separacion base en el paquete `genexe`:

- `genexe/ui.py`: interfaz grafica y ejecucion en background.
- `genexe/builder.py`: construccion del comando de PyInstaller y ejecucion del proceso.
- `genexe/dependency_detector.py`: deteccion de dependencias especiales.
- `genexe/config_store.py`: persistencia de configuracion.
- `genexe/models.py`: modelos del dominio.

### Problemas detectados

1. El detector trataba casi cualquier dependencia externa como `--collect-all`, lo que hace que PyInstaller copie contenido completo del paquete, incluyendo recursos innecesarios.
2. Habia evidencia de `.spec` viejos que estaban incluyendo `ms-playwright` en proyectos donde no correspondia y hasta rutas de modulos estandar como datos.
3. La GUI ya estaba en hilo secundario para compilar, pero no tenia soporte multiidioma ni acciones auxiliares como donacion.
4. El idioma de la interfaz no era configurable ni escalable.
5. No existia un documento interno que dejara clara la arquitectura y el proceso de compilacion del propio generador.
6. La posicion de la ventana no siempre se persistia al cerrar y el contenedor con scroll podia dejar componentes fuera de vista.
7. La deteccion de Tcl/Tk podia usar un `base_prefix` viejo guardado en configuracion aunque la compilacion se ejecutara con otro Python.

### Riesgos de refactorizacion

1. Algunos paquetes con imports dinamicos muy particulares pueden seguir necesitando parametros manuales adicionales de PyInstaller.
2. Cambiar el detector de dependencias era delicado porque si se quitaba demasiado se podia romper la compilacion de ciertos proyectos.
3. Cambiar la GUI sin preservar `StringVar`, colas y flujo en background podia introducir bloqueos o perdida de estado.

## 2. Plan de mejora

### Que se cambio

1. Se refino el detector para que PyInstaller haga el trabajo normal de analisis de imports y solo se agreguen recursos especiales cuando realmente hacen falta.
2. Se mantuvo soporte explicito para `tkinter` y `playwright`, que son los casos donde si se necesitan datos adicionales.
3. Se agrego soporte multiidioma basado en archivos JSON externos.
4. Se mejoro la GUI con selector de idioma, deteccion automatica de icono del proyecto y boton `Comprame una cerveza`.
5. Se conservaron el flujo actual, la configuracion, la ejecucion en background y la compatibilidad CLI.

### Por que

El objetivo principal fue reducir ejecutables inflados sin sacrificar compatibilidad y dejar la aplicacion lista para evolucionar con menos acoplamiento.

### Impacto esperado

1. Menos uso de `--collect-all` en paquetes comunes.
2. Menor probabilidad de generar `.exe` de cientos de megas por dependencias arrastradas de mas.
3. Mejor mantenibilidad de la GUI gracias al catalogo de traducciones.
4. Mejor experiencia para usuarios en espanol e ingles.

## 3. Nueva arquitectura

```text
generadorejecutablespython/
|-- generadorejecutables.py        # Punto de entrada GUI/CLI
|-- generadorejecutables.ico       # Icono para compilar el generador
|-- config_generador.json          # Configuracion persistente
|-- genexe/
|   |-- builder.py                 # Orquestacion de PyInstaller
|   |-- config_store.py            # Lectura/escritura de configuracion
|   |-- dependency_detector.py     # Analisis de dependencias y recursos especiales
|   |-- i18n.py                    # Catalogo de traducciones
|   |-- models.py                  # Modelos del dominio
|   |-- ui.py                      # Interfaz grafica
|   |-- locales/
|       |-- es.json                # Textos en espanol
|       |-- en.json                # Textos en ingles
```

### Separacion frontend/backend

- Frontend: `genexe/ui.py`
- Backend: `genexe/builder.py`, `genexe/dependency_detector.py`, `genexe/config_store.py`, `genexe/models.py`
- Infraestructura de idioma: `genexe/i18n.py` y `genexe/locales/*.json`

## 4. Codigo completo actualizado

El codigo actualizado queda directamente en el proyecto y mantiene compatibilidad con el flujo existente:

- GUI: `generadorejecutables.py`
- Backend: `genexe/*.py`
- Multiidioma: `genexe/locales/*.json`

Cambios principales implementados:

1. El detector ahora revisa modulos locales del proyecto para encontrar dependencias especiales anidadas.
2. Solo usa `collect-all` y `copy-metadata` en paquetes conocidos que lo requieren, como `playwright`.
3. La GUI permite cambiar idioma sin reiniciar la app.
4. Se detecta automaticamente un icono con el mismo nombre del script seleccionado si existe.
5. El generador usa `generadorejecutables.ico` como icono propio cuando esta disponible.

## 5. Implementacion de multiidioma

El soporte multiidioma se implemento con catalogos JSON externos:

- `genexe/locales/es.json`
- `genexe/locales/en.json`

Ventajas:

1. Agregar un nuevo idioma solo requiere un nuevo archivo JSON.
2. No es necesario cambiar la logica de la GUI para ampliar idiomas.
3. El idioma seleccionado se guarda en `config_generador.json`.

## 6. Instrucciones de compilacion

### Requisitos

1. Tener `pyinstaller` instalado en el entorno donde se compila.
2. Estar ubicado en la carpeta raiz del proyecto.

### Compilar el generador como aplicacion de escritorio

Usa el icono `generadorejecutables.ico` que ya esta en la misma carpeta:

```powershell
pyinstaller --noconfirm --onefile --windowed --icon generadorejecutables.ico generadorejecutables.py
```

### Resultado esperado

1. No debe mostrarse consola, porque se usa `--windowed`.
2. El ejecutable funciona como app de escritorio.
3. El icono del ejecutable sera el `.ico` de la carpeta raiz.

### Compilar un script objetivo desde la aplicacion

1. Selecciona el archivo `.py`.
2. Si existe un `.ico` con el mismo nombre base en la misma carpeta, se autocompleta.
3. Si el proyecto usa `playwright` o `tkinter`, el generador anade solo los recursos especiales necesarios.
4. Si un paquete usa imports dinamicos no detectados por PyInstaller, puedes seguir usando el campo de parametros extra.

## Nota final

Se priorizo no romper el comportamiento existente. La mejora principal ataca la causa mas probable del sobrepeso de los `.exe`: la inclusion demasiado agresiva de dependencias y recursos completos.
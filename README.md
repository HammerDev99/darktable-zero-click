# EdicionFotos — Zero-Click con Darktable

Automatización de revelado fotográfico en segundo plano (sin abrir la interfaz
de Darktable) orientada a contenido de **aventura, agua y adrenalina** para
Instagram y TikTok. El pipeline escanea una carpeta de fotos, aplica un look
elegido en paralelo sobre todos los núcleos del procesador, y entrega archivos
listos para publicar — por línea de comandos o desde una app de escritorio
con previsualización en vivo.

Este documento describe qué hace el proyecto, cómo se usa (CLI y app), y cómo
está construido por dentro.

> **Documentación (divulgación progresiva, framework CDAID v2)**
> - **Nivel 1** — [`CLAUDE.md`](CLAUDE.md): 8 reglas críticas + estado + navegación.
> - **Nivel 2** — este `README.md`: arquitectura interna profunda.
> - **Nivel 3** — [`docs/`](docs/): trazabilidad PDCA →
>   [plannings](docs/plannings/) (Plan) ·
>   [sprints](docs/sprints/) (Do) ·
>   [validate](docs/validate/) (Check/Act).
>
> **Nivel de adopción del framework**: la **estructura documental PDCA y el
> formato de SPEC/Auditoría** de CDAID v2 se adoptan desde el Sprint 01, porque
> reflejan fielmente cómo se desarrolló (investigar → verificar contra la
> fuente de verdad → implementar → auditar → corregir). Las **convenciones de
> código de apps en capas** (Result[T,E], DTOs frozen, pytest/ruff/mypy) se
> adoptaron a partir del **Sprint 02** (paquete instalable, ver §6 y §7) —
> hasta entonces el proyecto era un script de un solo autor sin capas, y esos
> puntos se documentaron como `DIVERGENCIA JUSTIFICADA` en
> [AUDIT_01–03](docs/validate/README.md). El punto que sigue sin aplicar es
> **DI/contenedor de servicios**: el proyecto no tiene servicios con ciclo de
> vida que lo requieran (ver `AUDIT_04`).

---

## 1. Filosofía: Zero-Click

El objetivo es que el usuario **nunca abra Darktable**. Todo el revelado ocurre
por `darktable-cli`, el mismo motor de procesamiento que la aplicación
gráfica, sin ventana. Un "look" completo (exposición, reducción de ruido,
recuperación de sombras/luces, color, grano de película) se describe como un
archivo `.xmp` que se envía junto a cada foto; el motor lee la receta y
exporta el resultado.

Sobre esa base hay dos maneras de producir un look, y el proyecto ofrece ambas:

- **Escenas** (`src/model/presets.py`): looks curados a mano para agua/aventura,
  con módulos que se auto-ajustan por foto (recuperación de sombras/luces,
  ruido perfilado por ISO).
- **Películas** (`src/model/peliculas.py`): emulaciones de película analógica
  real (Velvia, Portra, Kodachrome...) aplicadas como tabla de color (LUT).

Esta lógica vive en el paquete instalable **`src/`** (estructura MVC desde el
Sprint 06) — compartida entre el CLI y la app de escritorio (ver §5).
`darktable-cli` se localiza automáticamente por plataforma
(`src/utils/plataforma.py`), no es una ruta fija en el código.

---

## 2. Requisitos

- **Darktable 5.6** instalado — macOS: `/Applications/darktable.app`
  (detectado automáticamente); Windows: diseñado pero no verificado aún
  (Planning 02, Fase E, diferida hasta terminar la reestructuración de
  Planning 03). Si no se encuentra, el CLI y la app lo indican con un mensaje
  guiado.
- **Python 3.10+**. El paquete depende de **PySide6** en runtime (la app de
  escritorio la necesita); `pytest`/`pytest-qt`/`ruff`/`mypy`/`pyinstaller`
  son solo para desarrollo (`pip install -e ".[dev]"`). El CLI en sí
  (`src/model/`) no usa nada fuera de stdlib — PySide6 solo lo importa la capa
  `view/`.

**Setup de desarrollo:**

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -x   # 69 tests, portables
.venv/bin/ruff check .
.venv/bin/mypy
```

`QT_QPA_PLATFORM=offscreen` evita que los tests de la interfaz (`pytest-qt`)
necesiten un display real — útil en CI o al correr desde terminal sin GUI.

---

## 3. Estructura de carpetas

```
EdicionFotos/
├── src/                          # NÚCLEO (paquete instalable, layout MVC)
│   ├── __main__.py                  # entrypoint: python3 -m src / app empaquetada
│   ├── model/                       # dominio: sin dependencias de GUI
│   │   ├── orquestador.py              # Value Objects (Look, Tamano), CLI, concurrencia
│   │   ├── presets.py                  # 8 "escenas" + constructores de parámetros binarios
│   │   ├── peliculas.py                # sistema de películas (LUTs) + resolución de nombres
│   │   └── luts_personalizados.py      # generador de LUTs propios (curva + split-tone)
│   ├── view/                        # widgets PySide6, sin lógica de negocio
│   │   ├── app.py                      # ZeroClickApp (QMainWindow), conecta señales
│   │   ├── main.py                     # iniciar_app(): valida darktable, arranca Qt
│   │   ├── selector.py                 # SelectorFotos: abrir carpeta, listar fotos
│   │   ├── panel_looks.py              # PanelLooks: pestañas Escenas/Películas
│   │   ├── visor.py                    # VisorComparativo: paneles Original | Editada
│   │   └── progreso.py                 # DialogoProgreso: barra de progreso del lote
│   ├── controller/                  # coordinación async entre view y model
│   │   └── motor_previews.py           # ColaPreviews (ThreadPoolExecutor + caché en disco)
│   ├── utils/                       # infraestructura genérica, sin conocimiento de dominio
│   │   ├── plataforma.py               # localiza darktable-cli por SO (Result[T,E])
│   │   └── resultado.py                # Success/Failure minimalista, sin dependencia externa
│   └── assets/                      # recursos consumidos en runtime
│       ├── presets/                    # XMP generados por model/presets.py (cache, gitignored)
│       │   └── peliculas/                 # XMP de películas, generados al vuelo (cache)
│       └── luts/                       # LUTs de emulación de película
│           ├── HaldCLUT/                  # colección RawTherapee (294 archivos, CC0, gitignored)
│           └── Custom/                    # LUTs propios (model/luts_personalizados.py)
│
├── config/                       # empaquetado, aislado del núcleo
│   ├── build_app.py                 # invoca PyInstaller + firma ad-hoc (codesign)
│   └── ZeroClick.spec                # spec regenerado por PyInstaller (referencia)
│
├── data/                          # datos personales, gitignored (solo .gitkeep trackeado)
│   ├── fotos_raw/                    # ENTRADA: fotos RAW o JPG a procesar
│   └── fotos_procesadas/             # SALIDA: fotos procesadas, listas para publicar
│       ├── previews/                    # muestras comparativas de --previews
│       └── previews_peliculas/          # muestras comparativas de --previews-peliculas
│
├── tests/                         # pytest — 69 tests, portables (sin datos gitignored)
│   └── scratch/                      # herramientas de diagnóstico manual (no en el gate:
│                                      # no matchea test_*.py, pytest no las colecciona)
├── docs/                          # trazabilidad PDCA (plannings/sprints/validate)
├── pyproject.toml                 # empaquetado (package-dir=src) + config pytest/ruff/mypy
└── .gitignore
```

No hay shims de compatibilidad en la raíz: los módulos de `model/` se corren
directo como módulo (`python3 -m model.orquestador`, ver §4) — un archivo
intermedio de una línea no aportaba nada sobre eso.

---

## 4. Guía de uso — línea de comandos

Antes de la primera vez: generar los XMP de las 8 escenas.

```bash
python3 -m model.presets
```

### Procesar un lote

```bash
python3 -m model.orquestador                    # lote completo, escena 'natural'
python3 -m model.orquestador oceano             # lote completo, escena 'oceano'
python3 -m model.orquestador oceano --completo  # resolución original (archivo/impresión)
python3 -m model.orquestador --lista            # ver las 8 escenas y su descripción
```

Por defecto exporta a **1080×1920** (9:16, el formato de Reels/TikTok/Stories)
con calidad JPEG 88 — Instagram recomprime cualquier imagen que pase de 1080 px
de ancho o ~1.5 MB, así que entregar el tamaño exacto evita esa doble
compresión.

**Política de resolución**: el pipeline **nunca escala hacia arriba**
(`--upscale false` explícito) — ampliar inventa píxeles y degrada la calidad.
Tres casos posibles:

| Fuente vs. objetivo (1080×1920) | Resultado |
|---|---|
| Mayor (lo normal: Insta360 = 2250×4000) | Se reduce para encajar en el objetivo |
| Igual o similar | Pasa casi intacta |
| **Menor** (recortes, capturas, fotos viejas) | Se exporta tal cual **y el lote lo avisa**: `[AVISO: WxH — la foto original es menor al objetivo de redes; se exportó sin ampliar]` |

El chequeo se hace sobre el archivo exportado (parser JPEG propio en
`orquestador.py::dimensiones_jpg`, solo stdlib) cuando el lado largo queda por
debajo de 1080 px. En modo `--completo` no aplica: ahí siempre sale la
resolución original.

### Comparar looks antes de procesar el lote

```bash
python3 -m model.orquestador --previews                    # 1ª foto, las 8 escenas
python3 -m model.orquestador --previews IMG_0145.jpg        # foto específica
```

### Películas (emulación analógica)

```bash
python3 -m model.orquestador --peliculas                    # listar las 294 disponibles
python3 -m model.orquestador --pelicula "velvia 50"         # lote completo con esa película
python3 -m model.orquestador --pelicula "portra 400 uc"     # búsqueda por palabras
python3 -m model.orquestador --previews-peliculas IMG.jpg   # 10 películas curadas, comparativa
```

Los nombres de película llevan sufijos de revelado heredados de la colección:
`+`/`++` = más contraste (push), `-`/`--` = menos (pull).

### Generar un LUT propio

```bash
python3 -m model.luts_personalizados     # (re)genera los LUTs de luts/Custom/
python3 -m model.orquestador --pelicula "zeroclick"   # usarlo como cualquier película
```

---

## 5. Usar la aplicación de escritorio

La app (PySide6, macOS) cubre el mismo pipeline con interfaz gráfica y
previsualización en vivo — no reemplaza al CLI, comparte el mismo núcleo
(`model/`).

**Arrancar en desarrollo** (con el venv activado, desde la raíz del repo):

```bash
python3 -m src
```

**Construir el `.app` distribuible:**

```bash
.venv/bin/python config/build_app.py           # empaqueta + firma ad-hoc
.venv/bin/python config/build_app.py "Mi Identidad"  # firma con una identidad real
```

El resultado queda en `dist/ZeroClick.app` (`build/` y `dist/` son temporales
de PyInstaller, gitignored).

### Flujo de la interfaz

1. **Abrir Carpeta** (`SelectorFotos`) — carga todas las fotos válidas
   (RAW o JPG) de un directorio; avisa en la lista si una foto queda por
   debajo del objetivo de redes (1080 px de lado largo).
2. **Elegir un look** (`PanelLooks`) — dos pestañas: Escenas (las 8 curadas) y
   Películas (catálogo con búsqueda difusa, igual que `--pelicula` en el CLI).
3. **Ver la comparación** (`VisorComparativo`) — al seleccionar una foto y un
   look, aparecen dos paneles lado a lado: **Original** (el archivo fuente,
   cargado directo, sin pasar por darktable) y **Editada** (el preview con el
   look aplicado, generado async por `ColaPreviews` y cacheado en disco por
   la combinación foto+look+mtime). Si el archivo original es un RAW real que
   Qt no puede decodificar, el panel Original muestra un aviso de texto en
   vez de una imagen rota.
4. **Elegir resolución y carpeta de salida** (opcional) — un combo
   "Redes (1080×1920)" / "Completa (resolución original)" controla el
   `Tamano` del lote (mismos perfiles `SOCIAL`/`COMPLETO` que `--completo`
   en el CLI); el botón "Elegir carpeta de salida..." abre un selector de
   carpeta y recuerda la elección entre sesiones (`QSettings`). Sin elegir
   nada, el comportamiento es el de siempre: `SOCIAL` y
   `data/fotos_procesadas/`.
5. **Procesar Lote** — corre `ejecutar_lote()` sobre **todas** las fotos
   cargadas en el selector con el look y la resolución activos, en un hilo
   de fondo (la UI no se congela). Un diálogo modal (`DialogoProgreso`)
   muestra el avance foto por foto; el botón se deshabilita mientras corre
   y se reactiva al terminar, con un resumen final (correctas / con error)
   y la ruta de salida real usada.

El progreso entre el hilo de procesamiento y los widgets viaja por señales Qt
con tipos primitivos (`Signal(bool, str)`, `Signal(int, int)`) — PySide6 no
puede marshalear tipos Python customizados (como `Result[T,E]`) entre hilos;
ver §6.9 y `docs/sprints/SPRINT_06`.

### Registro de actividad (logs)

Tanto la app como el CLI registran el procesamiento en segundo plano —
inicio/fin de lote, resultado y duración de cada invocación de
`darktable-cli`, errores — en un archivo con rotación (5MB × 3 backups),
además de la consola. En macOS: `~/Library/Logs/ZeroClick/zeroclick.log`
(ver `utils/logging_config.py`, §6.7). Útil para diagnosticar sin depender
de haber visto la terminal en el momento.

---

## 6. Arquitectura interna

### 6.1 El orquestador: concurrencia y aislamiento de procesos

`model/orquestador.py` no reimplementa revelado fotográfico — es una capa de
**orquestación** sobre `darktable-cli`. Por cada foto lanza un proceso
`darktable-cli` independiente vía `subprocess.run`, coordinados con
`ThreadPoolExecutor` (`MAX_WORKERS = 3`, cada uno con una fracción de los
hilos OpenMP disponibles vía `OMP_NUM_THREADS`, para no saturar la máquina).

El detalle no obvio: **cada proceso corre con su propia base de datos y
directorio de configuración temporales** (`--configdir <tmp>`,
`--library :memory:`). Sin esto, dos procesos de Darktable en paralelo chocan
al intentar bloquear la base de datos SQLite compartida (`database is locked`).
Cada llamada crea su `tempfile.mkdtemp()`, lo usa, y lo borra en un `finally`.

```python
comando = [
    str(darktable_cli), str(entrada), str(xmp), str(salida),
    "--width", str(ancho), "--height", str(alto),
    "--upscale", "false",            # nunca ampliar (ver Politica de resolucion, S4)
    "--core",
    "--configdir", configdir,        # aislamiento: config temporal
    "--library", ":memory:",         # aislamiento: sin BD compartida
    "--conf", f"plugins/imageio/format/jpeg/quality={calidad}",
    "--conf", "plugins/darkroom/workflow=scene-referred (sigmoid)",
    "--conf", f"plugins/darkroom/lut3d/def_path={DIR_LUTS}",
    "--conf", "opencl=FALSE",        # evita fallos de OpenCL/Metal en macOS
]
```

`OpenCL` se desactiva a propósito: en macOS con procesos concurrentes produce
fallos de `cl2Metal`. La pérdida de velocidad se compensa con la
paralelización a nivel de proceso. `darktable_cli` no es una constante
hardcodeada: se resuelve una sola vez por ejecución con
`utils.plataforma.detectar_darktable()` (§6.6) y se pasa explícito por
parámetro — sin variable global, testeable por inyección (ver `AUDIT_04`).

`ejecutar_lote()` acepta un callback opcional `al_completar(entrada, exito,
mensaje)`, invocado por cada foto terminada — es lo que usa la app (§5) para
alimentar la barra de progreso sin depender de la salida por stdout del CLI
(ver `AUDIT_08`).

### 6.2 Cómo se construye un XMP (el núcleo técnico del proyecto)

Un `.xmp` de Darktable es XML con una lista de módulos (`<rdf:li>`), cada uno
con un blob binario en hexadecimal (`darktable:params`) que es un **struct de C
serializado tal cual lo usa Darktable internamente**. No hay una API pública
para generarlos: hay que replicar el layout exacto de memoria del struct C de
cada módulo.

El método: descargar el código fuente de `release-5.6.0` en GitHub, localizar
el `typedef struct dt_iop_<modulo>_params_t { ... }` de cada módulo, y construir
el blob con `struct.pack` campo por campo, en el mismo orden y tipo. Ejemplo real
(`sigmoid`, `presets.py`):

```c
// src/iop/sigmoid.c — struct real de darktable 5.6
typedef struct dt_iop_sigmoid_params_t {
  float middle_grey_contrast;
  float contrast_skewness;
  float display_white_target;
  float display_black_target;
  dt_iop_sigmoid_methods_type_t color_processing;  // enum -> int32
  float hue_preservation;
  float red_inset, red_rotation, green_inset, green_rotation,
        blue_inset, blue_rotation;
  float purity;
  dt_iop_sigmoid_base_primaries_t base_primaries;  // enum -> int32
} dt_iop_sigmoid_params_t;
```

```python
# presets.py — construcción equivalente en Python
def sigmoid_v3(contrast=1.5, skew=0.0):
    p = f(contrast, skew, 100.0, 0.0152)
    p += i(0)                      # color_processing = per channel
    p += f(100.0)                  # hue_preservation
    p += f(0.0) * 6                # insets/rotaciones RGB
    p += f(0.0)                    # purity
    p += i(0)                      # base_primaries = working profile
    assert len(p) == 56            # verificación de tamaño exacto del struct
    return p
```

Cada función de `presets.py` termina en un `assert len(p) == N`: es la
verificación de que el layout coincide byte a byte con lo que Darktable espera.
Si el tamaño no calza, Darktable descarta el módulo en silencio (esto es
justamente lo que estaba roto en el XMP original del proyecto, construido a
mano sin verificar contra el código fuente).

El número de versión del módulo (`darktable:modversion`) también importa: cada
struct tiene una versión asociada (`DT_MODULE_INTROSPECTION(N, ...)` en el
fuente C) y hay que declararla igual en el XMP.

Otro detalle clave del XMP raíz:

```xml
darktable:auto_presets_applied="0"
```

Con `"0"`, Darktable complementa el historial con su stack automático
scene-referred (exposición, calibración de color por EXIF, reconstrucción de
luces) antes de aplicar los módulos explícitos del XMP. Con `"1"` (el valor por
defecto de un XMP "ya terminado") no lo hace — este fue otro punto de falla del
XMP original.

`build_xmp()` en `presets.py` ensambla la lista de módulos `(nombre, versión,
params)` en el XML final; todas las escenas y películas pasan por esta misma
función.

### 6.3 Sistema de escenas (`model/presets.py`)

`PRESETS` es un diccionario `{nombre: Escena}` — la fuente de verdad de las 8
escenas. `Escena` es un `@dataclass(frozen=True)` con campos tipados (un typo
en un campo falla al instante con `TypeError`, no en silencio — ver
`AUDIT_03`):

- `sigmoid`: `(contraste, skew)` — solo se aplica a RAW (el mapeo de tonos;
  un JPG de cámara ya viene tone-mapeado).
- `diffuse`: `"fast"` / `"normal"` / `None` — variante del preset oficial de
  contraste local.
- `te`: `(topología, fuerza)` — tone equalizer, recuperación de sombras/luces.
- `haze`: fuerza de eliminación de neblina/turbidez (0 = desactivado).
- `velvia`: intensidad del boost de saturación selectiva.
- `cb`: dict de parámetros de `colorbalancergb` (el módulo de gradación de
  color: tinte y luminancia por zona tonal, saturación, contraste).

`ensamblar_escena(escena)` construye, por escena, las dos listas de módulos
(RAW —que suma `denoiseprofile` y `sigmoid`— y JPG); `main()` las escribe en
`src/assets/presets/<nombre>_raw.xmp` / `<nombre>_jpg.xmp`.

**Lección de diseño documentada en el código:** `velvia` y `haze` corren
*después* de `colorbalancergb` en el pipeline de Darktable, así que amplifican
cualquier tinte cálido que ya esté en la imagen. Sobre un cielo grande y plano,
eso convierte una calidez sutil en un naranja marcado. Las escenas cálidas
(`profundo`, `dorado`) resolvieron esto aplicando el tinte solo en
`midtones`/`highlights` (nunca `global_`) y con `velvia`/`haze` bajos — son
escenas pensadas para su sujeto real (buceo en azul, atardecer), no para
cualquier cielo.

### 6.4 Sistema de películas (`model/peliculas.py`)

La colección **RawTherapee Film Simulation** (licencia CC0, 294 archivos
HaldCLUT `.png`) vive en `src/assets/luts/HaldCLUT/`. `peliculas.py` no la
reprocesa: la indexa y genera XMP al vuelo.

- `listar_peliculas()` — recorre `src/assets/luts/` (`rglob`) y devuelve
  `{nombre_visible: ruta_relativa}`.
- `resolver_pelicula(query)` — búsqueda difusa: normaliza (minúsculas, sin
  tildes) y exige que **todas** las palabras del query aparezcan en el nombre.
  Si hay una coincidencia exacta entre varias, gana; si hay una sola variante
  "neutra" (sin sufijo `+`/`-`), se prefiere; si sigue ambiguo, devuelve la
  lista de candidatos para que el usuario afine la búsqueda.
- `lut3d_v3(ruta)` — construye el struct del módulo `lut3d` (12 940 bytes:
  ruta del archivo en 512 bytes + colorspace/interpolación + buffers vacíos
  para LUT comprimida). Darktable resuelve `ruta_relativa` contra
  `plugins/darkroom/lut3d/def_path` (pasado por `orquestador.py` como `--conf`
  apuntando a `src/assets/luts/`).
- `construir_xmps_pelicula(ruta, destino_raw, destino_jpg)` — monta una base
  técnica neutra (ruido, tone equalizer suave, contraste local) + el módulo
  `lut3d`. **Sin** `colorbalancergb` ni `velvia`: el color debe salir puro del
  stock de película, no mezclado con gradación propia.

`orquestador.py` genera estos XMP la primera vez que se pide una película y los
deja en caché en `src/assets/presets/peliculas/<slug>_{raw,jpg}.xmp`.

### 6.5 LUTs propios (`model/luts_personalizados.py`)

Complementa el sistema de películas con LUTs calculados matemáticamente (sin
depender de ningún archivo externo). Genera un `.cube` de tamaño `N³` aplicando:

1. Una curva de contraste en S (`smoothstep`) por canal.
2. Un split-tone ponderado por luminancia (pesos Rec.709): un tinte para las
   zonas oscuras (`sombras`) y otro para las claras (`luces`), interpolados
   por qué tan clara es cada muestra de color.

El primer LUT de esta librería, **"ZeroClick Teal Orange"**, quedó fijo en
`src/assets/luts/Custom/` y aparece en el catálogo de películas como cualquier
Velvia o Portra (`--pelicula "zeroclick"`). Es reproducible: correr
`python3 -m model.luts_personalizados` lo regenera byte a byte igual.

### 6.6 Abstracción de plataforma y `Result[T,E]` (`utils/plataforma.py`, `utils/resultado.py`)

La ruta al binario `darktable-cli` no está hardcodeada. `utils/resultado.py`
define un `Result[T,E]` propio y minimalista (`Success`/`Failure`, dos
`@dataclass(frozen=True)` genéricas, sin dependencia externa — se evaluó la
librería `returns` y se descartó para no sumar una dependencia nueva por un
caso de uso pequeño, ver `docs/sprints/SPRINT_02`).

`utils.plataforma::detectar_darktable(sistema=None)` devuelve `Result[Path,
str]`: prueba la ruta conocida de la plataforma (macOS verificado; Windows
diseñado pero no probado en máquina real, Fase E del Planning 02), luego cae a
`PATH` (`shutil.which`), y si no encuentra nada devuelve `Failure` con un
mensaje guiado (enlace de instalación) — nunca una excepción para un caso de
fallo esperado. Tanto `main()` del CLI como `iniciar_app()` de la app resuelven
esto una sola vez y lo pasan explícito como parámetro (`darktable_cli: Path`)
por toda la cadena de llamadas; no hay estado global mutable, lo que lo hace
trivial de testear por inyección (`tests/test_plataforma.py`).

### 6.7 Logging interno (`utils/logging_config.py`)

Registra en segundo plano lo que hace el sistema — inicio/fin de lote,
resultado y duración de cada invocación de `darktable-cli`, errores — sin
depender de que alguien haya visto la terminal en el momento (Sprint 08,
`docs/plannings/PLANNING_04`).

- `configurar_logging()` — configura (una sola vez; llamadas repetidas no
  duplican handlers) el logger `"zeroclick"` con un `RotatingFileHandler`
  (5MB × 3 backups) al directorio de logs del SO, más un `StreamHandler` a
  consola. `logging` de stdlib, sin dependencia externa.
- `obtener_dir_logs(sistema=None)` — igual patrón que
  `detectar_darktable(sistema=None)`: inyectable para tests, por defecto
  `platform.system()`. macOS: `~/Library/Logs/ZeroClick/`.
- Conectado en `main()` (CLI, siempre) y en `iniciar_app()` (GUI, solo si
  `test_mode=False` — llamarlo durante los tests escribiría en el directorio
  de logs real de la máquina, el mismo tipo de efecto secundario que
  corrompía los XMP reales antes de corregirse, ver `AUDIT_09`/G-00 en
  `PLANNING_04`).
- `ejecutar_lote()`/`procesar_imagen()` usan `logger.info`/`logger.error` en
  vez de `print()`: el handler de consola reproduce el mismo mensaje que
  antes veía el CLI, así que no se pierde salida interactiva, y además queda
  persistido en archivo.

### 6.8 Motor de previews y cola async (`controller/motor_previews.py`)

Capa de coordinación entre `view/` y `model/`: genera previews a baja
resolución (720×720, `PREVIEW_TAMANO`) sin bloquear la interfaz.

- `clave_cache(entrada, look)` — hash MD5 de (ruta absoluta, mtime de la
  foto, slug del look, mtime de su XMP). Si la foto o el XMP cambian, la
  clave cambia y se regenera el preview; si no, se reusa el cacheado.
- `generar_preview(...)` — chequea el caché en disco; si no existe, llama a
  `procesar_imagen()` (la misma función que usa el lote completo, solo que a
  menor resolución) y devuelve `Result[Path, str]`.
- `ColaPreviews` — envuelve un `ThreadPoolExecutor` (por defecto 1-2 workers):
  `encolar()` devuelve un `Future` (deduplicado por clave de caché, así que
  pedir el mismo preview dos veces no relanza el trabajo); `cancelar_pendientes()`
  cancela lo que no haya empezado a correr — útil cuando el usuario cambia de
  foto/look antes de que termine el preview anterior.

`VisorComparativo` (§5, §6.9) es el único consumidor: registra un callback en
el `Future` que emite una señal Qt con el resultado.

### 6.9 Capa de vista (`view/*.py`)

Widgets PySide6, sin lógica de negocio propia — solo orquestan llamadas a
`model/` y `controller/` y reaccionan a eventos de usuario:

- `app.py::ZeroClickApp` (`QMainWindow`) — arma el layout (selector + panel de
  looks + combo de resolución + botón de carpeta de salida + botón de
  procesar, a la izquierda; visor a la derecha), conecta las señales, y
  contiene `_procesar_lote()` (lanza `ejecutar_lote()` en un
  `threading.Thread`, ver §5). `self.carpeta_salida` (persistida en
  `QSettings("ZeroClick","ZeroClick")`) y el `QComboBox` de resolución
  (`SOCIAL`/`COMPLETO`) reemplazan lo que antes era `DIR_SALIDA`/`SOCIAL`
  fijos a fuego — Sprint 08, `PLANNING_04`.
- `main.py::iniciar_app(test_mode=False)` — valida `darktable-cli` al
  arranque (`QMessageBox.critical` + salida si falta), construye
  `ZeroClickApp` y arranca el loop de Qt. `test_mode=True` se salta la
  validación real para poder testear la construcción de la UI sin depender
  de que darktable esté instalado en la máquina que corre los tests.
- `selector.py::SelectorFotos` — botón "Abrir Carpeta" (`QFileDialog`) +
  lista de fotos válidas del directorio elegido.
- `panel_looks.py::PanelLooks` — pestañas Escenas/Películas;
  `obtener_look_seleccionado()` construye el `Look` (Value Object) vía los
  factory methods de `model.orquestador` (`look_escena`/`look_pelicula`).
- `visor.py::VisorComparativo` — los dos paneles Original/Editada descritos
  en §5. La señal `_preview_listo = Signal(bool, str)` es el patrón que se
  repite en toda la capa de vista para cruzar resultados desde hilos de
  fondo: **PySide6 no puede marshalear tipos Python customizados
  (`Result[T,E]`) entre hilos**, solo primitivos — un bug real que congeló el
  visor durante el Sprint 06 hasta rediseñar la señal (ver
  `docs/sprints/SPRINT_06`).
- `progreso.py::DialogoProgreso` — diálogo modal con `QProgressBar`;
  `foto_procesada(exito: bool, mensaje: str)` recibe primitivos por la misma
  razón.

### 6.10 Empaquetado (`config/`)

`config/build_app.py` invoca PyInstaller directo (flags CLI, no el `.spec`
como fuente de verdad — el `.spec` en `config/ZeroClick.spec` queda como
artefacto regenerado, útil para revisión pero no es lo que ejecuta el build)
con `src/__main__.py` como entry script y `src/assets/` como datos a bundlear,
y firma el `.app` resultante con `codesign` (identidad ad-hoc `-` por
defecto, o una identidad real como argumento).

`src/__main__.py` es intencionalmente un archivo de una línea de lógica
(`from view.main import iniciar_app`) sin rama condicional por modo
frozen/dev — se probó con una rama `sys.frozen` (como usa el repo de
referencia de la reestructuración) y **falló en el build real**
(`ModuleNotFoundError: No module named 'src.view'`): en este proyecto
PyInstaller resuelve `model`/`view`/`controller`/`utils` como paquetes planos
igual en dev y en frozen, así que la rama no hacía falta (ver `AUDIT_09`).

---

## 7. Decisiones y lecciones (orden cronológico resumido)

1. **Diagnóstico inicial**: el XMP maestro original (hecho a mano fuera de
   este proyecto) tenía parámetros binarios corruptos/fuera de rango que
   Darktable descartaba en silencio — la foto "procesada" salía idéntica a un
   revelado por defecto.
2. **Reconstrucción verificada**: cada módulo se reconstruyó empaquetando bytes
   según el struct C real de la fuente de Darktable 5.6, con `assert` de
   tamaño como red de seguridad.
3. **8 escenas para agua/aventura**: reemplazo de un set genérico por looks con
   nombre y propósito (oceano, profundo, tormenta, adrenalina, dorado,
   tropical, bn), con exportación nativa a 1080×1920 para redes.
4. **Camino A — motor mejorado**: se sumaron tone equalizer, haze removal y
   velvia a las 8 escenas. Encontró y resolvió el problema de amplificación de
   tintes cálidos descrito en §6.3.
5. **Camino B — películas reales**: se incorporó la colección CC0 de
   RawTherapee (294 emulaciones) vía el módulo `lut3d`, con búsqueda difusa de
   nombres y generación de XMP al vuelo.
6. **LUT propio**: el filtro teal-orange usado para validar el módulo `lut3d`
   antes de descargar la colección se formalizó como generador reproducible y
   se fijó como película permanente ("ZeroClick Teal Orange").
7. **Sprint 02 — núcleo como paquete**: `AUDIT_03` reemplazó dicts sueltos por
   Value Objects (`Escena`, `Tamano`, `Look`). Se extrajo todo a un paquete
   instalable con `Result[T,E]` propio, detección de plataforma, y los
   primeros 35 tests pytest — la base compartida para el CLI y la futura app.
8. **Sprint 03 — motor de previews**: caché en disco por (foto, look, mtime)
   y `ColaPreviews` para generar previews sin bloquear una futura UI.
9. **Sprint 04 — app de escritorio**: primera versión de la interfaz PySide6
   (selector, panel de looks, visor, diálogo de progreso).
10. **Sprint 05 — distribución macOS**: empaquetado con PyInstaller y firma
    ad-hoc del `.app`.
11. **Sprint 06 — reestructuración MVC + funcionalidad real**: migración del
    paquete a `src/{model,view,controller,utils,assets}` (layout del repo de
    referencia `GestionExpedienteElectronico_Version1`); conexión real del
    botón "Procesar Lote" a la cola de exportación (antes era un stub);
    corrección de un bug de marshaling entre hilos que congelaba el visor;
    comparación lado a lado Original\|Editada; eliminación de los shims de
    compatibilidad en la raíz. Ver `AUDIT_08`/`AUDIT_09`.

---

## 8. Extender el proyecto

**Agregar una escena nueva**: añadir una entrada `Escena(...)` al diccionario
`PRESETS` en `src/model/presets.py` (copiar una existente como plantilla) y
correr `python3 -m model.presets`.

**Curar una película nueva**: añadir su nombre exacto (tal como aparece en
`--peliculas`) a la lista `CURADAS` en `src/model/peliculas.py`.

**Generar un LUT propio nuevo**: añadir una entrada a `LUTS_PERSONALIZADOS` en
`src/model/luts_personalizados.py` con los desplazamientos de color deseados
para `sombras` y `luces`, y correr el script.

**Tocar la interfaz gráfica**: los widgets viven en `src/view/`; cualquier
resultado que cruce de un hilo de fondo hacia un widget debe viajar por una
señal Qt con tipos primitivos (`bool`, `str`, `int`...), nunca con `Result[T,E]`
u otro tipo Python customizado (§6.9).

Tras cualquiera de estos cambios, si tocaste código (no solo datos), corre el
gate de calidad antes de comitear: `QT_QPA_PLATFORM=offscreen .venv/bin/pytest
-x && .venv/bin/ruff check . && .venv/bin/mypy` (§2).

---

## 9. Licencias y créditos

- Motor de revelado: [Darktable](https://www.darktable.org/) (GPLv3).
- Colección de películas: [RawTherapee Film Simulation Collection](https://rawpedia.rawtherapee.com/Film_Simulation)
  (CC0 / dominio público), descargada de rawtherapee.com.
- Interfaz gráfica: [PySide6](https://doc.qt.io/qtforpython/) (Qt for Python, LGPLv3).
- Todo el código de este proyecto (`.py`) es propio, escrito para este flujo
  de trabajo específico.

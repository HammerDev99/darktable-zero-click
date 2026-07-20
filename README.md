# EdicionFotos — Zero-Click con Darktable

Automatización de revelado fotográfico en segundo plano (sin abrir la interfaz
de Darktable) orientada a contenido de **aventura, agua y adrenalina** para
Instagram y TikTok. Un script escanea una carpeta de fotos, aplica un look
elegido en paralelo sobre todos los núcleos del procesador, y entrega archivos
listos para publicar.

Este documento describe qué hace el proyecto, cómo se usa, y cómo está
construido por dentro — pensado como insumo para portarlo a una aplicación de
escritorio con interfaz gráfica y previsualización en vivo.

> **Documentación (divulgación progresiva, framework CDAID v2)**
> - **Nivel 1** — [`CLAUDE.md`](CLAUDE.md): 6 reglas críticas + estado + navegación.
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
> adoptaron a partir del **Sprint 02** (paquete `zeroclick/`, ver §5 y §8) —
> hasta entonces el proyecto era un script de un solo autor sin capas, y esos
> puntos se documentaron como `DIVERGENCIA JUSTIFICADA` en
> [AUDIT_01–03](docs/validate/README.md). El punto que sigue sin aplicar es
> **DI/contenedor de servicios**: el proyecto no tiene servicios con ciclo de
> vida que lo requieran (ver `AUDIT_04`).

---

## 1. Filosofía: Zero-Click

El objetivo es que el usuario **nunca abra Darktable**. Todo el revelado ocurre
por línea de comandos (`darktable-cli`), que es el mismo motor de procesamiento
que la aplicación gráfica, sin ventana. Un "look" completo (exposición,
reducción de ruido, recuperación de sombras/luces, color, grano de película) se
describe como un archivo `.xmp` que se envía junto a cada foto; el motor lee la
receta y exporta el resultado.

Sobre esa base hay dos maneras de producir un look, y el proyecto ofrece ambas:

- **Escenas** (`zeroclick/presets.py`): looks curados a mano para agua/aventura,
  con módulos que se auto-ajustan por foto (recuperación de sombras/luces,
  ruido perfilado por ISO).
- **Películas** (`zeroclick/peliculas.py`): emulaciones de película analógica
  real (Velvia, Portra, Kodachrome...) aplicadas como tabla de color (LUT).

Desde el Sprint 02 (Planning 02, Fase A), esta lógica vive en el paquete
instalable **`zeroclick/`** — compartido entre el CLI actual y la futura app de
escritorio (ver §8). `darktable-cli` se localiza automáticamente por
plataforma (`zeroclick/plataforma.py`), ya no es una ruta fija en el código.

---

## 2. Requisitos

- **Darktable 5.6** instalado — macOS: `/Applications/darktable.app`
  (detectado automáticamente); Windows: diseñado pero no verificado aún
  (Planning 02, Fase E). Si no se encuentra, el CLI lo indica con un mensaje
  guiado.
- **Python 3.10+**. El CLI en sí sigue sin dependencias externas (solo
  stdlib); `pytest`/`ruff`/`mypy` son solo para desarrollo (`pip install -e ".[dev]"`).

**Setup de desarrollo** (opcional — el CLI funciona con `python3` del sistema
sin instalar nada):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -x          # 35 tests, portables (no requieren luts/ ni fotos reales)
.venv/bin/ruff check .
.venv/bin/mypy
```

---

## 3. Estructura de carpetas

```
EdicionFotos/
├── zeroclick/                  # NUCLEO (paquete instalable)
│   ├── presets.py                 # 8 "escenas" curadas + constructores de parámetros binarios
│   ├── peliculas.py                # sistema de películas (LUTs) + resolución de nombres
│   ├── luts_personalizados.py      # generador de LUTs propios (curva + split-tone)
│   ├── orquestador.py              # CLI, concurrencia, invocación de darktable-cli
│   ├── plataforma.py               # localiza darktable-cli por SO (Result[T,E])
│   └── resultado.py                # Success/Failure minimalista, sin dependencia externa
│
├── orquestador.py, presets.py,     # shims de compatibilidad — `python3 orquestador.py ...`
│   luts_personalizados.py            sigue funcionando igual que antes del paquete
│
├── tests/                      # pytest — 35 tests, portables (sin datos gitignored)
├── pyproject.toml              # empaquetado + config de pytest/ruff/mypy
│
├── fotos_raw/                 # ENTRADA: fotos RAW o JPG a procesar
├── fotos_procesadas/           # SALIDA: fotos procesadas, listas para publicar
│   ├── previews/                 # muestras comparativas de --previews
│   └── previews_peliculas/       # muestras comparativas de --previews-peliculas
│
├── presets/                    # XMP generados por presets.py (8 escenas × raw/jpg)
│   └── peliculas/                # XMP de películas, generados al vuelo (cache)
│
└── luts/                       # LUTs de emulación de película
    ├── HaldCLUT/                 # colección RawTherapee (294 archivos, CC0)
    └── Custom/                   # LUTs propios (luts_personalizados.py)
```

---

## 4. Guía de uso

Antes de la primera vez: generar los XMP de las 8 escenas.

```bash
python3 presets.py
```

### Procesar un lote

```bash
python3 orquestador.py                    # lote completo, escena 'natural'
python3 orquestador.py oceano             # lote completo, escena 'oceano'
python3 orquestador.py oceano --completo  # resolución original (archivo/impresión)
python3 orquestador.py --lista            # ver las 8 escenas y su descripción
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
python3 orquestador.py --previews                    # 1ª foto, las 8 escenas
python3 orquestador.py --previews IMG_0145.jpg        # foto específica
```

### Películas (emulación analógica)

```bash
python3 orquestador.py --peliculas                    # listar las 294 disponibles
python3 orquestador.py --pelicula "velvia 50"         # lote completo con esa película
python3 orquestador.py --pelicula "portra 400 uc"     # búsqueda por palabras
python3 orquestador.py --previews-peliculas IMG.jpg   # 10 películas curadas, comparativa
```

Los nombres de película llevan sufijos de revelado heredados de la colección:
`+`/`++` = más contraste (push), `-`/`--` = menos (pull).

### Generar un LUT propio

```bash
python3 luts_personalizados.py     # (re)genera los LUTs de luts/Custom/
python3 orquestador.py --pelicula "zeroclick"   # usarlo como cualquier película
```

---

## 5. Arquitectura interna

> Los módulos referenciados por nombre abajo (`orquestador.py`, `presets.py`,
> `peliculas.py`) viven físicamente en `zeroclick/` desde el Sprint 02 — los
> archivos del mismo nombre en la raíz son shims de una línea que preservan
> las invocaciones `python3 orquestador.py ...` tal cual. Nuevo desde esa
> misma fase: `zeroclick/plataforma.py` (localiza `darktable-cli` por SO) y
> `zeroclick/resultado.py` (`Result[T,E]` propio, sin dependencia externa).

### 5.1 El orquestador: concurrencia y aislamiento de procesos

`orquestador.py` no reimplementa revelado fotográfico — es una capa de
**orquestación** sobre `darktable-cli`. Por cada foto lanza un proceso `darktable-cli`
independiente vía `subprocess.run`, coordinados con `ThreadPoolExecutor`
(`MAX_WORKERS = 3`, cada uno con una fracción de los hilos OpenMP disponibles
vía `OMP_NUM_THREADS`, para no saturar la máquina).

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
fallos de `cl2Metal`. La pérdida de velocidad se compensa con la paralelización
a nivel de proceso. `darktable_cli` ya no es una constante hardcodeada: se
resuelve una sola vez por ejecución con `zeroclick.plataforma.detectar_darktable()`
(§5.6) y se pasa explícito por parámetro — sin variable global, testeable por
inyección (ver `AUDIT_04`).

### 5.2 Cómo se construye un XMP (el núcleo técnico del proyecto)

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

### 5.3 Sistema de escenas (`presets.py`)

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
`presets/<nombre>_raw.xmp` / `presets/<nombre>_jpg.xmp`.

**Lección de diseño documentada en el código:** `velvia` y `haze` corren
*después* de `colorbalancergb` en el pipeline de Darktable, así que amplifican
cualquier tinte cálido que ya esté en la imagen. Sobre un cielo grande y plano,
eso convierte una calidez sutil en un naranja marcado. Las escenas cálidas
(`profundo`, `dorado`) resolvieron esto aplicando el tinte solo en
`midtones`/`highlights` (nunca `global_`) y con `velvia`/`haze` bajos — son
escenas pensadas para su sujeto real (buceo en azul, atardecer), no para
cualquier cielo.

### 5.4 Sistema de películas (`peliculas.py`)

La colección **RawTherapee Film Simulation** (licencia CC0, 294 archivos
HaldCLUT `.png`) vive en `luts/HaldCLUT/`. `peliculas.py` no la reprocesa: la
indexa y genera XMP al vuelo.

- `listar_peliculas()` — recorre `luts/` (`rglob`) y devuelve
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
  apuntando a `luts/`).
- `construir_xmps_pelicula(ruta, destino_raw, destino_jpg)` — monta una base
  técnica neutra (ruido, tone equalizer suave, contraste local) + el módulo
  `lut3d`. **Sin** `colorbalancergb` ni `velvia`: el color debe salir puro del
  stock de película, no mezclado con gradación propia.

`orquestador.py` genera estos XMP la primera vez que se pide una película y los
deja en caché en `presets/peliculas/<slug>_{raw,jpg}.xmp`.

### 5.5 LUTs propios (`luts_personalizados.py`)

Complementa el sistema de películas con LUTs calculados matemáticamente (sin
depender de ningún archivo externo). Genera un `.cube` de tamaño `N³` aplicando:

1. Una curva de contraste en S (`smoothstep`) por canal.
2. Un split-tone ponderado por luminancia (pesos Rec.709): un tinte para las
   zonas oscuras (`sombras`) y otro para las claras (`luces`), interpolados
   por qué tan clara es cada muestra de color.

El primer LUT de esta librería, **"ZeroClick Teal Orange"**, quedó fijo en
`luts/Custom/` y aparece en el catálogo de películas como cualquier Velvia o
Portra (`--pelicula "zeroclick"`). Es reproducible: correr
`python3 luts_personalizados.py` lo regenera byte a byte igual.

### 5.6 Abstracción de plataforma y `Result[T,E]` (`plataforma.py`, `resultado.py`)

Desde el Sprint 02, la ruta al binario `darktable-cli` ya no está hardcodeada.
`zeroclick/resultado.py` define un `Result[T,E]` propio y minimalista
(`Success`/`Failure`, dos `@dataclass(frozen=True)` genéricas, sin dependencia
externa — se evaluó la librería `returns` y se descartó para no sumar una
dependencia nueva por un caso de uso pequeño, ver `docs/sprints/SPRINT_02`).

`zeroclick/plataforma.py::detectar_darktable(sistema=None)` devuelve
`Result[Path, str]`: prueba la ruta conocida de la plataforma (macOS
verificado; Windows diseñado pero no probado en máquina real, Fase E del
Planning 02), luego cae a `PATH` (`shutil.which`), y si no encuentra nada
devuelve `Failure` con un mensaje guiado (enlace de instalación) — nunca una
excepción para un caso de fallo esperado. `main()` resuelve esto una sola vez
por ejecución y lo pasa explícito como parámetro (`darktable_cli: Path`) por
toda la cadena de llamadas; no hay estado global mutable, lo que lo hace
trivial de testear por inyección (`tests/test_plataforma.py`).

---

## 6. Decisiones y lecciones (orden cronológico resumido)

1. **Diagnóstico inicial**: el XMP maestro original (`master_auto.xml`, hecho
   a mano fuera de este proyecto) tenía parámetros binarios corruptos/fuera de
   rango que Darktable descartaba en silencio — la foto "procesada" salía
   idéntica a un revelado por defecto.
2. **Reconstrucción verificada**: cada módulo se reconstruyó empaquetando bytes
   según el struct C real de la fuente de Darktable 5.6, con `assert` de
   tamaño como red de seguridad.
3. **8 escenas para agua/aventura**: reemplazo de un set genérico por looks con
   nombre y propósito (oceano, profundo, tormenta, adrenalina, dorado,
   tropical, bn), con exportación nativa a 1080×1920 para redes.
4. **Camino A — motor mejorado**: se sumaron tone equalizer, haze removal y
   velvia a las 8 escenas. Encontró y resolvió el problema de amplificación de
   tintes cálidos descrito en §5.3.
5. **Camino B — películas reales**: se incorporó la colección CC0 de
   RawTherapee (294 emulaciones) vía el módulo `lut3d`, con búsqueda difusa de
   nombres y generación de XMP al vuelo.
6. **LUT propio**: el filtro teal-orange usado para validar el módulo `lut3d`
   antes de descargar la colección se formalizó como generador reproducible y
   se fijó como película permanente ("ZeroClick Teal Orange").
7. **Refactor anti-deuda + núcleo como paquete**: `AUDIT_03` reemplazó dicts
   sueltos por Value Objects (`Escena`, `Tamano`, `Look`) usando las skills de
   refactoring/design-patterns. El Sprint 02 extrajo todo a un paquete
   instalable `zeroclick/` con `Result[T,E]` propio, detección de plataforma,
   y 35 tests pytest — la base compartida para el CLI y la futura app de
   escritorio (Planning 02).

---

## 7. Extender el proyecto

**Agregar una escena nueva**: añadir una entrada `Escena(...)` al diccionario
`PRESETS` en `zeroclick/presets.py` (copiar una existente como plantilla) y
correr `python3 presets.py`.

**Curar una película nueva**: añadir su nombre exacto (tal como aparece en
`--peliculas`) a la lista `CURADAS` en `zeroclick/peliculas.py`.

**Generar un LUT propio nuevo**: añadir una entrada a `LUTS_PERSONALIZADOS` en
`zeroclick/luts_personalizados.py` con los desplazamientos de color deseados
para `sombras` y `luces`, y correr el script.

Tras cualquiera de estos cambios, si tocaste código (no solo datos), corre el
gate de calidad antes de comitear: `.venv/bin/pytest -x && .venv/bin/ruff
check . && .venv/bin/mypy` (§2).

---

## 8. Notas para una aplicación de escritorio

Este proyecto ya es un **paquete Python instalable** (`zeroclick/`, sin
dependencias externas en runtime) — una interfaz gráfica no necesita invocar
el CLI como subproceso: puede `pip install -e .` e importar las funciones
directamente. Esta sección se mantiene al día con cada Sprint que toque el
núcleo (ver `docs/plannings/PLANNING_02` para el plan completo de la app).

**Puntos de entrada útiles para una GUI:**

| Función | Módulo | Para qué sirve en una GUI |
|---|---|---|
| `presets.PRESETS` | `zeroclick.presets` | `Dict[str, Escena]` (dataclass tipada, campo `.desc`) — poblar un selector de escenas con descripción como tooltip |
| `peliculas.listar_peliculas()` | `zeroclick.peliculas` | Dict `{nombre: ruta}` de las 294+ películas — poblar un buscador/lista |
| `peliculas.resolver_pelicula(query)` | `zeroclick.peliculas` | Autocompletado: se le puede pasar el texto que el usuario va escribiendo; devuelve `(resultado, ambiguos)` |
| `plataforma.detectar_darktable()` | `zeroclick.plataforma` | Verificar al arranque de la app que darktable está instalado; devuelve `Result[Path, str]` — mostrar el mensaje guiado de `Failure` como diálogo si falta |
| `orquestador.look_escena(nombre)` / `look_pelicula(nombre, ruta)` | `zeroclick.orquestador` | Construyen un `Look` (Value Object con `.xmp_para(entrada)`) a partir de una escena o de un resultado de `resolver_pelicula()` |
| `orquestador.procesar_imagen(entrada, salida, look, hilos_omp, tamano, darktable_cli)` | `zeroclick.orquestador` | Procesa **una** foto y devuelve `(entrada, exito, mensaje)` — llamarla por imagen permite actualizar una barra de progreso en vivo en vez de esperar el lote completo |

**Para previsualización en vivo (renderizado):**

El patrón ya existe en `--previews` / `--previews-peliculas`: tomar **una**
foto y exportarla con **N** looks candidatos en paralelo, a tamaño reducido.
Es exactamente el flujo que necesita un panel de previsualización tipo
"filmstrip" (miniatura por look, click para ampliar) — las hojas de contactos
HTML generadas durante el desarrollo usan este mismo patrón de datos.

Dos cosas a tener en cuenta para que la previsualización se sienta instantánea:

- **Costo fijo por llamada**: cada invocación de `darktable-cli` tiene ~3-5 s
  de arranque (carga de binario, lensfun, etc.) *independiente* del tamaño de
  la imagen. Para previews rápidas conviene exportar a una resolución muy
  pequeña (p. ej. 400 px de lado largo) — el costo dominante sigue siendo el
  arranque, no el procesamiento.
- **Paralelismo ya resuelto**: `ejecutar_lote()` reparte el trabajo en el
  `ThreadPoolExecutor` existente; una GUI puede reusarlo tal cual para generar
  todas las miniaturas de preview a la vez en vez de una por una.

**Resolución de qué XMP usar** (`Look.xmp_para(entrada)`, método del Value
Object en `zeroclick.orquestador`) depende de la extensión del archivo de
entrada (RAW vs JPG) — cualquier UI que arme la lista de trabajos debe
preservar esa distinción; es la única bifurcación que separa "foto cruda" de
"foto ya revelada por la cámara" en todo el pipeline.

**Antes de procesar, verificar darktable**: llamar a `detectar_darktable()`
una vez al arranque de la app (no por foto) y guardar el `Path` resuelto —
exactamente el mismo patrón que usa `main()` del CLI (§5.6). Si devuelve
`Failure`, mostrar su mensaje tal cual: ya trae la URL de instalación.

---

## 9. Licencias y créditos

- Motor de revelado: [Darktable](https://www.darktable.org/) (GPLv3).
- Colección de películas: [RawTherapee Film Simulation Collection](https://rawpedia.rawtherapee.com/Film_Simulation)
  (CC0 / dominio público), descargada de rawtherapee.com.
- Todo el código de este proyecto (`.py`) es propio, escrito para este flujo
  de trabajo específico.

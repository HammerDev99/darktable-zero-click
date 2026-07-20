# Sprint 02 — Fase A: núcleo como paquete multiplataforma

**Fecha inicio**: 2026-07-19
**Objetivo**: Extraer el pipeline probado a un paquete instalable (`zeroclick/`) con quality gates reales, como base compartida para el CLI actual y la futura app de escritorio.
**Planning**: `docs/plannings/PLANNING_02_2026-07-19_app-escritorio.md` — Fase A
**Metodología**: SDD / CDAID v2 — primera vez en el proyecto que aplican las convenciones de código completas (Result[T,E], DTOs frozen, pytest/ruff/mypy), según lo previsto en el propio Planning 02.

## Estado General

Sprint 02 (Fase A): `[████████████████████████████████████████]` 100% (3/3 SPECs)

| Fase | Total | Completados |
|------|:-----:|:-----------:|
| A — Núcleo paquete | 3 | 3 |

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 0 |
| Estructura | 4 scripts sueltos en la raíz |
| `darktable-cli` | Ruta hardcodeada a macOS |
| Verificación de contrato | `assert` inline (no ejecutable como suite) |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-19 | SPEC-S02-A1 | Extracción a paquete `zeroclick/`, shims de compat, `pyproject.toml` | +1 (regresión hash) |
| 2026-07-19 | SPEC-S02-A2 | `detectar_darktable()` con `Result[T,E]`, macOS+Windows+PATH | +4 |
| 2026-07-19 | SPEC-S02-A3 | Suite completa: contrato de structs, resolución de películas, parser JPEG, value objects | +30 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Post-Sprint | Delta |
|---------|:----------:|:-----------:|:-----:|
| Tests | 0 | 35 | +35 |
| Archivos de test | 0 | 4 | +4 |
| `ruff check` | N/A | limpio | — |
| `mypy` | N/A | limpio (7 archivos) | — |
| Módulos en `zeroclick/` | 0 | 6 | +6 |

---

## SPEC-S02-A1: Extraer la librería a paquete `zeroclick/`

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase A |
| **Archivos** | `zeroclick/{__init__,presets,peliculas,orquestador,luts_personalizados}.py`, `pyproject.toml`, shims `presets.py`/`orquestador.py`/`luts_personalizados.py` en raíz |
| **Prioridad** | P0 — todo lo demás de Planning 02 depende de tener un paquete importable |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. `git mv` de los 4 módulos a `zeroclick/` (preserva historial).
2. `BASE_DIR` en cada módulo pasa de `parent` a `parent.parent` — ahora vive dentro del paquete, pero los datos (`fotos_raw/`, `luts/`, `presets/`) siguen en la raíz del proyecto. *(Provisional: cuando la Fase D empaquete la app, esto deberá migrar a un directorio de datos de usuario del SO — anotado, no resuelto aquí, fuera de alcance de A1)*.
3. Imports internos: `import peliculas` → `from zeroclick import peliculas`, etc.
4. `pyproject.toml`: metadata del paquete, `dependencies=[]` (el CLI sigue sin dependencias externas), `optional-dependencies.dev` con pytest/ruff/mypy.
5. Shims de una línea en la raíz para que `python3 orquestador.py ...`, `python3 presets.py`, `python3 luts_personalizados.py` seguir funcionando exactamente igual (backward compat, P3).

**Criterios de aceptación**:
- [x] `import zeroclick` funciona desde un entorno con el paquete instalado (`pip install -e .`)
- [x] El hash SHA-256 del conjunto de los 16 XMP de escena es idéntico al de antes del refactor (verificado dos veces: manualmente vía shell y luego formalizado como test — ver A3)
- [x] Los 6 modos del CLI (`--lista`, `--peliculas`, `--previews`, `--previews-peliculas`, `--pelicula`, lote de escena) funcionan igual a través del shim
- [x] Un lote real contra `darktable-cli` (6 fotos) procesa sin error

**Verificado**: 2026-07-19

---

## SPEC-S02-A2: Abstracción de plataforma para el binario

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, D5 — diseñar la abstracción desde el día uno aunque Windows sea Fase E |
| **Archivos** | `zeroclick/plataforma.py`, `zeroclick/resultado.py`, `zeroclick/orquestador.py` (main, procesar_imagen, ejecutar_lote, cmd_previews, cmd_lote) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. `zeroclick/resultado.py`: `Result[T,E]` mínimo (`Success`/`Failure`, sin dependencia externa — decisión documentada abajo).
2. `zeroclick/plataforma.py`: `detectar_darktable(sistema=None) -> Result[Path, str]`. Orden de búsqueda: ruta conocida de la plataforma → `PATH` (`shutil.which`) → `Failure` con mensaje guiado (URL de instalación).
3. `DARKTABLE_CLI` (constante hardcodeada) eliminada; `orquestador.py` resuelve una sola vez en `main()`, falla explícito si `Failure`, y enhebra la ruta como parámetro (`darktable_cli: Path`) por `procesar_imagen`/`ejecutar_lote`/`cmd_*` — sin variable global, testeable por inyección.

**Decisión de diseño — Result propio, no la librería `returns`**: el mapa de
stack-adaptation del framework sugiere `returns` como Result[T,E] por defecto
en Python. Se optó por una implementación propia mínima (2 dataclasses +
alias de tipo, ~25 líneas) para no introducir una dependencia externa nueva
en un proyecto que hasta ahora es 100% stdlib — coherente con el criterio ya
aplicado en `AUDIT_03` (mantener el proyecto ligero). Si el uso de `Result`
crece mucho en fases posteriores (manejo de errores más rico, `map`/`bind`),
reevaluar adoptar `returns`.

**Criterios de aceptación**:
- [x] `detectar_darktable(sistema="Darwin")` encuentra la instalación real en la máquina de desarrollo
- [x] `detectar_darktable(sistema="Windows")` y `"Linux"` devuelven `Failure` con mensaje guiado (no `KeyError`)
- [x] El CLI real (macOS) sigue procesando lotes sin cambio de comportamiento
- [x] Ningún estado global mutable: la ruta se pasa explícitamente

**Verificado**: 2026-07-19

---

## SPEC-S02-A3: Quality gates y tests de contrato

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02 — "aquí sí aplican pytest/ruff/mypy como quality gates" |
| **Archivos** | `tests/test_presets.py`, `tests/test_peliculas.py`, `tests/test_plataforma.py`, `tests/test_orquestador.py`, `pyproject.toml` (`[tool.pytest]`, `[tool.ruff]`, `[tool.mypy]`) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Convertir cada `assert len(p)==N` de `presets.py`/`peliculas.py` en un test pytest parametrizado — el mismo contrato, ahora ejecutable en CI y con reporte claro de cuál struct falló.
2. Test de regresión: hash SHA-256 del conjunto de XMP de las 8 escenas, formalización del chequeo manual usado en `AUDIT_03`.
3. Tests de `resolver_pelicula` sobre un catálogo **sintético** (no la colección real de 403MB, ausente en un clon fresco) — cubre los 6 casos verificados manualmente en `AUDIT_03`.
4. Tests de `dimensiones_jpg` sobre JPEGs **sintéticos** construidos byte a byte (no fotos reales, gitignored) — válidos solo hasta el marcador `SOF0`, que es todo lo que el parser necesita leer.
5. Tests de `detectar_darktable` (ver SPEC-S02-A2).
6. Tests de los Value Objects (`Tamano`, `Look`) — inmutabilidad y despacho `xmp_para()`.
7. Config de `ruff` (line-length 100, reglas E/F/I/UP) y `mypy` (no estricto — ver justificación) en `pyproject.toml`.

**Decisión de diseño — `mypy` no estricto**: se configuró `disallow_untyped_defs
= false`. Ir a `mypy --strict` habría exigido anotar retroactivamente ~850
líneas de código ya auditado y verificado (`AUDIT_01`-`03`) sin que ningún
SPEC de esta fase lo pidiera — habría sido alcance no solicitado. El gate
real y verificado es "cero errores bajo la configuración declarada", no
"tipado exhaustivo". Reevaluar `--strict` si una fase futura lo justifica.

**Ningún fixture depende de datos gitignored**: fue un criterio deliberado —
la suite debe pasar igual en un clon fresco del repo sin haber descargado la
colección de películas ni tener fotos reales. Se prefirió testear la lógica
pura (funciones de resolución/parsing) sobre catálogos e imágenes sintéticas,
en vez de fixtures binarios grandes commiteados o dependencias de red.

**Criterios de aceptación**:
- [x] `pytest -x` → 35 passed
- [x] `ruff check .` → limpio
- [x] `mypy` → limpio (7 archivos)
- [x] Ningún test depende de `luts/HaldCLUT/` ni de `fotos_raw/` reales
- [x] Los tests corren en < 1s (sin invocar `darktable-cli` — eso permanece como verificación manual/E2E, no unitaria)

**Verificado**: 2026-07-19

---

## Decisiones Tomadas

| # | Decisión | Razón | Alt. descartada |
|---|----------|-------|------------------|
| 1 | Entorno virtual (`.venv/`) en vez de instalar en el Python global | No contaminar el intérprete del sistema del usuario; estándar de empaquetado | `pip install --user` global |
| 2 | `Result` propio (25 líneas) en vez de la librería `returns` | Mantener cero dependencias externas en runtime, coherente con el criterio de `AUDIT_03` | Adoptar `returns` (dependencia nueva para un caso de uso pequeño) |
| 3 | `mypy` no estricto | Los 3 SPECs no piden tipado exhaustivo retroactivo; evitar alcance no solicitado | `mypy --strict` desde ya |
| 4 | Tests con catálogos/imágenes sintéticas, no fixtures reales | Portabilidad: la suite debe pasar en un clon fresco sin las 403MB de LUTs ni fotos personales | Commitear una copia reducida de `luts/` o de fotos como fixture |
| 5 | Hash de regresión recalculado en Python puro (no reusar el valor de `shasum` de AUDIT_03) | El formato de `shasum -a 256 file1 file2 \| shasum -a 256` incluye nombres de archivo y no es reproducible igual desde Python; se generó un hash propio, validado contra el mismo contenido ya verificado sin cambios | Intentar replicar bit a bit el pipeline de shell dentro de pytest |
| 6 | Un solo commit para toda la Fase A, no uno por SPEC | Los 3 SPECs se implementaron de forma acumulativa sobre los mismos archivos (`orquestador.py`, `pyproject.toml`) sin *staging* incremental entre ellos; separar los commits post-hoc habría sido cosmético, no una historia real de desarrollo incremental | 3 commits (uno por SPEC), como se planteó inicialmente en esta misma tabla |

## Trazas de Delegación

| Decisión | Propuesta IA | Aprobación Humano |
|----------|-------------|--------------------|
| Retomar como "orquestador de fase Do" siguiendo protocolo CDAID explícito | — | ✅ Instrucción directa del usuario, con protocolo detallado |
| Alcance: solo Fase A (no B/C/D) en esta continuación | Recomendado (Fase A = 1 sprint según Planning 02) | Implícito — el protocolo pedía "la siguiente fase pendiente", que es A |
| Commit por fase (no RED/GREEN separados ni uno por SPEC) — evita estados rotos en el historial de un repo solo-autor; ver decisión #6 arriba | Recomendado | — (reconciliación documentada, no bloqueante) |

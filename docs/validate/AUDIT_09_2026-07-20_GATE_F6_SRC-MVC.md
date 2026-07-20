# Auditoría #09 — Gate F6: Migración a src/ MVC + comparación lado a lado (cierre Sprint 06)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-20 |
| **Fase evaluada** | F-01/F-02 de PLANNING_03 (estructura `src/` MVC + empaquetado en `config/`) + feature de comparación Original\|Editada (fuera del alcance original del sprint, pedido explícitamente por el usuario) |
| **Agentes** | 1 (continuación dirigida, con `EnterPlanMode` previo para validar el layout objetivo) |
| **Skills** | — (protocolo CDAID aplicado directamente) |
| **Baseline** | 58 tests, ruff limpio, mypy limpio, paquete `zeroclick/` en la raíz |
| **Post-corrección** | 60 tests, ruff limpio, mypy limpio, `src/{model,view,controller,utils,assets}` + `config/`, sin ningún rastro de `zeroclick.*` como paquete importable |
| **Tasa SDD** | 100% (8/8) |
| **Veredicto** | **APROBADO** |

## 0. Contexto: por qué el layout es "literal" y no "adaptado"

Antes de tocar código se investigó el repo de referencia real que menciona
PLANNING_03 (`HammerDev99/GestionExpedienteElectronico_Version1`, vía `gh api`,
que sí es alcanzable aunque no está clonado localmente). Su estructura es
`src/{model,view,controller,utils,assets}` **sin** paquete envolvente, y con una
rama `sys.frozen`/dev en su `__main__.py` porque ese repo no es instalable con
pip (no tiene `pyproject.toml`). Se presentó esta disyuntiva al usuario — layout
literal (igual al de referencia) vs. adaptado (`src/zeroclick/{model,...}`,
preservando el paquete) — y el usuario eligió explícitamente el **literal**,
incluida la rama `sys.frozen`/dev. El Gate F6 documenta también dónde esa réplica
literal tuvo que ceder ante la realidad empírica (ver §3).

## 1. Checklist de Gate

### Estructural (F-01 + F-02)
- [x] `zeroclick/` migrado a `src/{model,view,controller,utils}`, con el mapeo
  de responsabilidad documentado (dominio → `model/`, coordinación async →
  `controller/`, widgets → `view/`, infraestructura genérica → `utils/`).
- [x] `presets/` y `luts/` (recursos) movidos a `src/assets/`; `luts/HaldCLUT/`
  (colección de terceros, 403MB) sigue gitignored y reproducible per README.
- [x] `build_app.py` y `ZeroClick.spec` movidos a `config/`, actualizados para
  apuntar a `src/__main__.py` y `src/assets/`.
- [x] `pyproject.toml` reconfigurado con `package-dir={"":"src"}` — el paquete
  sigue instalable con `pip install -e .`, sin manipular `sys.path` a mano en
  tests ni en los shims de la raíz.
- [x] Shims de compatibilidad en la raíz (`orquestador.py`, `presets.py`,
  `luts_personalizados.py`) y `scratch/debug_dt.py` actualizados.
- [x] `.gitignore` actualizado a las nuevas rutas de recursos.

### Funcional (feature adicional)
- [x] `VisorComparativo` muestra Original (síncrono, directo del archivo) y
  Editada (async, sin cambios de lógica) lado a lado.
- [x] Fallback de texto ("Vista previa no disponible") si `QPixmap` no decodifica
  el original (RAW real) en vez de dejar una imagen rota.

### Calidad
- [x] `ruff check .` limpio (incluye `known-first-party` para que el isort no
  trate `model`/`view`/`controller`/`utils` como third-party).
- [x] `mypy` limpio (31 archivos fuente, `mypy_path=src`, `explicit_package_bases=true`).
- [x] `pytest -x` → 60/60 (58 previos + 2 del feature de comparación).

## 2. Conformidad SDD (Protocolo 8 Puntos, forma estándar)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | Estructura reorganizada según el mapeo documentado; ningún módulo quedó "flotando" sin subpaquete. |
| P2 | CONFORME | El fallback de "Vista previa no disponible" en el visor evita una imagen rota en vez de fallar en silencio. |
| P3 | CONFORME | `ejecutar_lote`/`cmd_lote`/`cmd_previews` (CLI) siguen funcionando sin cambios de firma tras la migración. |
| P4 | CONFORME | Value Objects (`Look`, `Tamano`) sin cambios; ningún parámetro nuevo sin tipar. |
| P5 | CONFORME | `Result[T,E]` se mantiene en su rol (fallos de negocio esperados); el feature de comparación usa un simple `pixmap.isNull()` porque no es un fallo de negocio, es una limitación de formato de archivo. |
| P6 | CONFORME | RED→GREEN en `tests/test_ui_visor.py` (2 tests nuevos) + reparación mecánica de imports en 23 archivos de test/código para que el gate volviera a pasar tras la migración. |
| P7 | CONFORME | Se evitó una abstracción nueva para el feature (se reusó el patrón `QLabel` + `Signal(bool,str)` ya establecido); ver §4 por la simplificación aplicada al entrypoint. |
| P8 | CONFORME | Esta auditoría + `SPRINT_06` (cerrado) + `CLAUDE.md` reflejan el estado real. |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 8 |
| DIVERGENCIA JUSTIFICADA | 1 (documentada en §3, no cuenta contra la tasa: es una corrección post-verificación empírica, no un incumplimiento del protocolo) |
| DEFECTO | 0 |

**Tasa de paso**: 100% ✅

## 3. Divergencia del layout literal: la rama `sys.frozen`/dev

El usuario pidió explícitamente replicar la rama `sys.frozen`/dev del repo de
referencia en `src/__main__.py`. Se implementó tal cual, y se verificó
empíricamente construyendo el `.app` real (`config/build_app.py`) y
lanzándolo — **falló**: `ModuleNotFoundError: No module named 'src.view'`.
PyInstaller, en este proyecto, empaqueta `model`/`view`/`controller`/`utils`
como paquetes planos alcanzables **sin** el prefijo `src.` tanto en modo dev
como en modo frozen (a diferencia del toolchain del repo de referencia, donde
sí hace falta la rama). Se simplificó `src/__main__.py` a un único import sin
rama, y se reconstruyó y relanzó el `.app` — abrió limpio. Como consecuencia
directa, la exclusión de mypy que la rama dual necesitaba (mypy veía el mismo
archivo bajo dos nombres de módulo) también se retiró: ya no hacía falta.

Esta divergencia se limita a un archivo de 8 líneas sin lógica de negocio
(`src/__main__.py`); el resto del layout literal (paquetes planos sin
envoltorio `zeroclick`, `src/assets/`, `config/`) se mantuvo tal como se pidió.

## 4. Incidente de proceso: contenido no capturado en el primer commit

El commit `4717baa` (migración estructural) registró correctamente los
`git mv` de cada archivo, pero un `git add -A -- <rutas>` posterior con
múltiples pathspecs **no capturó el contenido editado** después de los
renames (imports corregidos, constantes de rutas, `pyproject.toml`) — quedó
comiteada la versión con `from zeroclick....` en 22 de 23 archivos afectados,
pese a que el gate local corrió correctamente contra el contenido real en
disco antes de comitear. Se detectó al reverificar el build frozen post-fix
del entrypoint (`git diff` mostraba cambios inesperados) y se corrigió con el
commit `df5c448`, verificando esta vez el contenido de cada archivo staged
(`git diff --cached`) antes de comitear, no solo `git status --short`
(que solo muestra la ruta y el estado, no si el contenido staged es el
correcto). **Lección para futuras sesiones**: tras un `git add -A --
<rutas>` con múltiples pathspecs, verificar `git diff --cached` de una
muestra de archivos antes de comitear — `git status --short` por sí solo no
es prueba de que el contenido correcto quedó indexado.

## 5. Verificación empírica (más allá del gate automatizado)

1. `python -m src` (modo dev, sin PyInstaller) — abrió limpio.
2. `config/build_app.py` → `.app` real construido y firmado (ad-hoc) →
   lanzado — abrió limpio tras la corrección de §3.
3. Smoke test con `darktable-cli` real (foto de muestra en carpeta scratch
   aislada, sin tocar `fotos_raw/`/`fotos_procesadas/` reales): captura de
   pantalla confirmando el panel Original con la foto sin editar y el panel
   Editada con el look "oceano" aplicado (más cálido/saturado), lado a lado,
   con el botón "Procesar lote" deshabilitándose y reactivándose alrededor
   del proceso (heredado del Gate F5).

## 6. Hallazgos Diferidos

- `README.md` sigue documentando la estructura `zeroclick/` pre-migración —
  su sincronización completa es F-03/Sprint 07, ya diferido en el roadmap del
  propio PLANNING_03. Se actualizaron únicamente los docstrings de cabecera de
  los archivos movidos (referencias triviales a rutas dentro del propio
  archivo que se estaba editando), no el README completo.
- Los hallazgos ya diferidos en AUDIT_08 §5 (`ColaPreviews.futuros` sin
  límite, `procesar_imagen` sin `Result[T,E]`, `orquestador.py` como God
  module) siguen abiertos — ninguno se tocó en este gate.

## 7. Veredicto
**APROBADO**. Sprint 06 queda cerrado: sus 5 tareas asignadas están hechas
(F-01, F-02, Procesar Lote real, barra de progreso, y el feature adicional de
comparación lado a lado). La estructura `src/` MVC está verificada no solo por
el gate automatizado sino por el motor real de darktable en dev y en el
binario empaquetado.

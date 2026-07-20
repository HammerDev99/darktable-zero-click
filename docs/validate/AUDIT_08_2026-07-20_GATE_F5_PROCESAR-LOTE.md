# Auditoría #08 — Gate F5: Higiene de gates + Procesar Lote real (Sprint 06)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-20 |
| **Fase evaluada** | Deuda pre-Sprint-06 (ruff, build/dist trackeados) + hallazgo #4 de SPRINT_06 ("Procesar Lote Estático") |
| **Agentes** | 1 (continuación dirigida) |
| **Skills** | — (protocolo CDAID aplicado directamente) |
| **Baseline** | 54 tests, **ruff ROTO (12 errores)**, mypy limpio, ~1294 archivos de build/dist trackeados |
| **Post-corrección** | 58 tests, ruff limpio, mypy limpio, 0 archivos de build/dist trackeados |
| **Tasa SDD** | 100% (8/8) |
| **Veredicto** | **APROBADO** |

## 0. Contexto: por qué esta auditoría cubre dos entregas

CLAUDE.md afirmaba "quality gates: todos limpios", pero el baseline real (PASO 0 de
continuación) mostró ruff roto con 12 errores. Se decidió sanear esa deuda antes de
tocar la funcionalidad — migrar código con bugs conocidos a una nueva estructura MVC
(F-01/F-02 de PLANNING_03) habría sido peor que corregirlo primero. Con el gate ya
verde, se abordó el hallazgo funcional de mayor valor declarado en SPRINT_06: el botón
"Procesar Lote" no exportaba nada.

## 1. Checklist de Gate

### Higiene (commit `c461036`)
- [x] `scratch/debug_dt.py`: E701 (statements en una línea) y E501 (líneas largas)
  corregidos sin cambiar su comportamiento como herramienta de diagnóstico.
- [x] `zeroclick/ui/visor.py`: import `Failure` sin usar, eliminado (F401).
- [x] `tests/test_main.py`, `zeroclick/ui/app.py`: imports reordenados (I001).
- [x] `build/` y `dist/` (~1294 archivos de PyInstaller) destrackeados con
  `git rm -r --cached`; ya estaban en `.gitignore` pero nunca se habían removido
  del índice.
- [x] `test_output.jpg` / `test_output_nat.jpg` (salidas sueltas de
  `scratch/debug_dt.py`) destrackeados y agregados al `.gitignore`.

### Funcional (commit `1326468`)
- [x] `ejecutar_lote()` acepta callback opcional `al_completar(entrada, exito,
  mensaje)`, invocado por cada trabajo terminado, sin romper la firma usada por
  `cmd_lote`/`cmd_previews` (CLI).
- [x] `DialogoProgreso.foto_procesada()` deja de aceptar `Result[T,E]`; recibe
  `(exito: bool, mensaje: str)` — mismo patrón ya validado en `VisorComparativo`.
- [x] Botón "Procesar Lote" en `app.py`: toma todas las fotos cargadas en el
  selector + el look activo del panel, corre `ejecutar_lote` en un
  `threading.Thread` de fondo, actualiza `DialogoProgreso` vía señales
  `Signal(bool, str)` / `Signal(int, int)`, se deshabilita mientras corre.
- [x] Salida real en `fotos_procesadas/` (o el directorio inyectado), con el
  nombre `{stem}_{slug}.jpg` — mismo esquema que `cmd_lote` del CLI.
- [x] Validado con `darktable-cli` real (no solo mockeado): ver sección 3.

### Calidad
- [x] `ruff check .` limpio (0 errores).
- [x] `mypy` limpio (15 archivos fuente).
- [x] `pytest -x` → 58/58 (54 previos + 2 de `ejecutar_lote` con callback + 2 de
  integración `_procesar_lote` en `test_ui_app.py`, nuevo).

## 2. Conformidad SDD (Protocolo 8 Puntos, forma estándar)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | Estructura de paquete (`zeroclick/`) sin alterar; la migración a `src/` (F-01/F-02) queda para después, deliberadamente. |
| P2 | CONFORME | `_procesar_lote` avisa con `QMessageBox` si no hay fotos cargadas, en vez de fallar en silencio. |
| P3 | CONFORME | `ejecutar_lote` mantiene compatibilidad con `cmd_lote`/`cmd_previews` (parámetro nuevo con default `None`). |
| P4 | CONFORME | Value Objects (`Look`, `Tamano`) reutilizados sin cambios; el callback usa tipos primitivos por diseño (cruce de hilos). |
| P5 | CONFORME | `Result[T,E]` se mantiene en `motor_previews`/`plataforma`; se retira explícitamente de `DialogoProgreso` porque ahí el fallo (marshaling entre hilos) no es de negocio, es una restricción técnica de PySide6 — documentado en el docstring del método. |
| P6 | CONFORME | RED→GREEN en `test_orquestador.py` (callback), `test_ui_progreso.py` (firma primitiva) y `test_ui_app.py` (integración botón↔hilo↔diálogo, nuevo). |
| P7 | CONFORME | Sin abstracciones nuevas más allá de lo pedido; se reutilizó el patrón de `threading.Thread` + `Signal` ya establecido por `ColaPreviews`/`VisorComparativo` en vez de introducir una segunda cola. |
| P8 | CONFORME | Esta auditoría + `SPRINT_06` reflejan el estado real; pendiente marcar el punto 4 de SPRINT_06 como hecho (ver sección 6). |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 8 |
| DIVERGENCIA JUSTIFICADA | 0 |
| DEFECTO | 0 |

**Tasa de paso**: 100% ✅

## 3. Verificación con darktable-cli real

Se corrió un script de humo (no forma parte de la suite pytest, vive fuera del repo
en el scratchpad de la sesión) que:
1. Copia 1 foto real de `fotos_raw/` a una carpeta scratch aislada.
2. Redirige `orquestador.DIR_SALIDA` a una carpeta de salida scratch (no toca
   `fotos_procesadas/` real).
3. Lanza `ZeroClickApp` de verdad (Qt real, no offscreen), carga la carpeta,
   selecciona la escena "Natural" y hace click real en "Procesar lote".

Resultado observado:
- `darktable-cli` corrió como subproceso real; log: `[OK] IMG_0145.jpg ->
  IMG_0145_natural.jpg` — `Finalizado en 8.9s: 1 correctas, 0 con error.`
- Archivo `IMG_0145_natural.jpg` (458257 bytes) apareció en la carpeta de salida.
- Capturas (`win.grab()`) confirman: botón "Procesar lote" habilitado antes del
  click, **deshabilitado** durante el procesamiento, y **reactivado** al terminar.
- El diálogo final reportó el conteo real: `1 correctas, 0 con error.`

## 4. Correcciones Aplicadas
- 12 errores de ruff (ver checklist de Higiene).
- ~1294 archivos de `build/`/`dist/` + 2 jpgs sueltos, destrackeados de git.
- Bug de marshaling latente en `DialogoProgreso.foto_procesada()` (recibía
  `Result[T,E]`), corregido *antes* de conectar la cola — evita repetir el mismo
  bug que ya mordió a Gemini en `VisorComparativo` (ver `SPRINT_06`, hallazgo #3).

## 5. Hallazgos Diferidos

Del reordenamiento de reglas de esta sesión, quedan pendientes para el cierre del
Sprint 06 y no se tocaron en este gate (fuera de alcance funcional deliberado):

1. **`ColaPreviews.futuros` sin límite** (`motor_previews.py`): el dict solo se
   limpia en `cancelar_pendientes()`; en sesión larga crece sin techo. No
   bloquea Sprint 06, pero es candidato a F-01 si se toca `motor_previews.py`.
2. **`procesar_imagen()` devuelve `tuple[Path, bool, str]`** en vez de
   `Result[T,E]` (contradice la Regla 8 de CLAUDE.md), pero está envuelto por
   `generar_preview` y por el nuevo callback de `ejecutar_lote`. Tocarlo ahora
   movería la base de 58 tests sin necesidad funcional inmediata.
3. **`orquestador.py` sigue siendo God module** (366 líneas: dominio + CLI +
   constantes globales). La migración F-01/F-02 (estructura `src/` MVC) debería
   partirlo, no solo trasladarlo de carpeta.
4. **Barra de progreso "ligada a los eventos de la cola"** (punto 5 de
   SPRINT_06): implementada vía señales del hilo de `ejecutar_lote`, no de
   `ColaPreviews` — son colas semánticamente distintas (preview cancelable vs.
   lote no cancelable de una sola pasada). Documentar esta distinción en
   README si se retoma F-03.

## 6. Actualización de estado (SPRINT_06 / CLAUDE.md)

- SPRINT_06, punto 4 ("Conectar el botón Procesar Lote... hoy NO exporta"):
  **resuelto**, marcar `[x]`.
- SPRINT_06, punto 5 ("Barra de progreso visual ligada a los eventos de la
  cola"): **resuelto** (ver sección 3), marcar `[x]`.
- CLAUDE.md, tabla de Estado Actual, fila "Quality gates": ya es cierto que
  `pytest -x` + `ruff check .` + `mypy` están limpios — antes era falso.
- Quedan abiertos en SPRINT_06 únicamente los puntos de F-01/F-02 (estructura
  `src/` MVC, mover `build_app.py`/`ZeroClick.spec` a `config/`).

## 7. Veredicto
**APROBADO**. El gate de calidad volvió a ser verde de verdad (no solo en la
documentación), y la funcionalidad de mayor valor pendiente del Sprint 06 — la
exportación masiva real — quedó conectada y verificada contra el motor real de
darktable, no solo contra mocks.

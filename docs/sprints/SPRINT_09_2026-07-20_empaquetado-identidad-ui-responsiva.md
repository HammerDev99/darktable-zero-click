# Sprint 09 — Empaquetado, identidad de la app y UI responsiva

**Fecha inicio**: 2026-07-20
**Fecha cierre**: 2026-07-21
**Estado**: COMPLETADO — ver [AUDIT_13](../validate/AUDIT_13_2026-07-21_GATE_H_CIERRE_FASE_H.md)
**Objetivo**: Nombre propio visible ("Darktable Zero Click"), icono simple,
ventana que nunca se sale de la pantalla, previews que escalan proporcionalmente,
y robustez de E/S del backlog diferido en AUDIT_11/AUDIT_12.
**Planning**: `docs/plannings/PLANNING_05_2026-07-20_empaquetado-identidad-ui-responsiva.md` — Fase H
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 09 (Fase H): `[██████████████████████████████████████]` 100% (6/6 SPECs)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| H-01 — Identidad (nombre) | 1 | 1 |
| H-04 — Previews responsivos | 1 | 1 |
| H-03 — Ventana acotada a pantalla | 1 | 1 |
| H-02 — Icono | 1 | 1 |
| H-05 — Robustez de E/S | 1 | 1 |
| H-06 — Cierres baratos (opcional) | 1 | 1 |

Orden de ejecución: H-01 → H-04 → H-03 → H-02 → H-05 → H-06 (ver Planning 05,
§"Orden de ejecución recomendado").

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 102 |
| `ruff check` | limpio |
| `mypy` | limpio |

Nota: la venv local (`.venv/`) apuntaba a una ruta obsoleta
(`~/Desktop/EdicionFotos`, el repo se movió a `~/Documents/GitHub/EdicionFotos`)
y se recreó al iniciar este sprint (`pip install -e ".[dev]"`). No es un
cambio de código, solo del entorno de desarrollo local.

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-20 | SPEC-S09-H01 | Nombre "Darktable Zero Click" en `setApplicationName`/`setApplicationDisplayName` (`view/main.py`), `setWindowTitle` (`view/app.py`), `CFBundleName`/`CFBundleDisplayName` en `config/ZeroClick.spec` — commits `1ef1799` (RED), `4340344` (GREEN) | +1 |
| 2026-07-20 | SPEC-S09-H04 | `_LabelEscalable` (`view/visor.py`): guarda el pixmap de origen, reescala en `resizeEvent` con `KeepAspectRatio`, `SizePolicy.Ignored` + `TAMANO_MINIMO_PANEL=200` (antes `TAMANO_PANEL=720` fijo, causa raíz del desborde) — commits `69c0e6c` (RED), `4fb423b` (GREEN) | +5 |
| 2026-07-20 | Fix (verificación visual real, 13") | La verificación real en la Mac de 13" mostró un bug no capturado por los tests: `columna` (contenedor de cada panel en `_panel()`) se quedaba en `SizePolicy.Preferred` y no reclamaba el espacio sobrante ante `layout_paneles`, dejándolo como relleno en vez de dárselo al `QLabel` `Ignored`. Corregido con `columna.setSizePolicy(Expanding, Expanding)` — commits `a042a80` (RED, reproduce el bug: alto no crecía), `5994f54` (GREEN) | +1 |
| 2026-07-20 | Ajuste (mismo hallazgo visual) | Intento de darle más ancho al visor: proporción visor:panel-controles subida de 1:2 a 1:3 en `layout_principal` (`app.py`) — commits `2a547b1` (RED), `30fa1fc` (GREEN) | +1 |
| 2026-07-20 | Hallazgo (verificación visual real, 13", tras el ajuste de proporción) | **El ajuste de proporción no fue suficiente**: el usuario confirmó en su Mac de 13" que la imagen sigue sin cambio sustancial de tamaño, más chica que con el `TAMANO_PANEL=720` fijo de antes de H-04. Causa: el `TAMANO_PANEL` viejo forzaba hasta 720×720px *sin importar la ventana* (eso era el bug de desborde); ahora el tamaño depende del espacio real, y en la ventana `1000×700` actual (sin H-03) ese espacio real —descontando chrome + 2 paneles lado a lado— es menor a 720px. **No es un defecto de la lógica de escalado** (probada y correcta, criterios de la SPEC H-04 cumplidos) — es que la ventana actual no alcanza. Registrado como **DIF-05-02** en Planning 05, con ajuste explícitamente pendiente (no descartado): retomar después de H-03 (más espacio real por defecto) y, si no alcanza, evaluar apilar Original/Editada en vertical en vez de lado a lado (las fotos objetivo del proyecto son verticales 9:16) | 0 (sin cambio de código — decisión de alcance) |

| 2026-07-21 | SPEC-S09-H03 | `_tamano_acotado()` (función pura) + `_ajustar_tamano_a_pantalla()` en `view/app.py`: `resize(min(deseado=1400x900, 90% de availableGeometry()))`, centrada, `setMinimumSize(1000, 640)` como piso. Reemplaza el `resize(1000, 700)` fijo — commits `e421515` (RED), `bf5c3f6` (GREEN). **Verificado visualmente en la Mac de 13" real**: ventana abrió en `1296×768` (antes fija en `1000×700`), centrada, sin tocar bordes — mejora directa sobre DIF-05-02 (más aire para los paneles), aunque esa sigue diferida para revisión más profunda | +4 |
| 2026-07-21 | SPEC-S09-H02 | `src/assets/icon/generar_icono.py` (spike visual, sin TDD estricto): dibuja el icono con QPainter, 2 variantes mostradas al usuario en un artifact de comparación — eligió "Teal Orange". PNG maestro versionado en `src/assets/icon/zeroclick.png` — commit `2dcc5d9` (tests + asset). Wiring con TDD normal: `build_app.py::generar_icns()` (`.icns` vía `sips`+`iconutil`, `sistema` inyectable, `None` fuera de macOS) + `_actualizar_info_plist()` (post-procesa `Info.plist` con `plistlib`) + `QApplication.setWindowIcon()` en `view/main.py` — commits `2dcc5d9` (RED), `4cb480a` (GREEN), `a72743a` (`.spec` `icon=`, documental). **Verificado visualmente**: icono visible en el Dock en modo dev (captura de la Mac real) | +5 |
| 2026-07-21 | Corrección de H-01 (defecto encontrado durante H-02) | El `.spec` **no es la fuente de verdad del build** (`build_app.py` usa flags CLI, PyInstaller regenera su propio spec — ya documentado en `README.md` §6.10, pasado por alto al cerrar H-01). `CFBundleDisplayName` no llegaba al `.app` real porque PyInstaller CLI no tiene flag para esa clave de `Info.plist`. Corregido en el mismo cambio que H-02 (`_actualizar_info_plist()`) — sin commit propio, incluido en `4cb480a` | 0 (cubierto por los tests de H-02) |
| 2026-07-21 | SPEC-S09-H05 (DIF-04-10) | `Tamano.formato` validado contra `FORMATOS_VALIDOS = {"jpg","png","tif"}` en `__post_init__` — commits `a7ad7ee` (RED), `d5b3fc4` (GREEN) | +2 |
| 2026-07-21 | SPEC-S09-H05 (DIF-04-07, logs) | `configurar_logging()` agrega el handler de consola antes del de archivo y envuelve `mkdir`+`RotatingFileHandler` en `try/except OSError` — degrada a solo-consola en vez de tumbar la app antes de mostrar la UI — commits `4e69045` (RED), `d5dc817` (GREEN) | +1 |
| 2026-07-21 | SPEC-S09-H05 (DIF-04-07 carpeta salida, DIF-04-08, DIF-04-11) | `_crear_carpeta_salida()` en `view/app.py` captura `OSError` del `mkdir` de la carpeta de salida (`_procesar_lote()` y `_exportar_foto_actual()`) y avisa con `QMessageBox.critical`; la carpeta restaurada de `QSettings` se valida (`is_dir()` + `os.access(W_OK)`) o se ignora con `logger.warning`; nueva señal `_error_inesperado` + handler `_on_error_inesperado()`: `tarea()` en ambos hilos captura cualquier excepción no prevista y avisa en vez de morir en silencio — commits `5b50c20` (RED), `65349e9` (GREEN) | +7 |
| 2026-07-21 | SPEC-S09-H06 (DIF-04-09) | `_flags_comunes(tamano, configdir)` deduplica las ~12 líneas de flags de darktable-cli entre `procesar_imagen()` y `_ejecutar_grupo()` — commits `00a6009` (RED), `9c8a401` (GREEN, refactor puro, sin cambio de comportamiento confirmado con la suite existente) | +3 |
| 2026-07-21 | SPEC-S09-H06 (DIF-04-06) | `_conectar_marca_de_cierre()` registra `"--- sesion cerrada ---"` vía `aboutToQuit`, simétrico a la marca de arranque (AUDIT_11) — commits `4a066a9` (RED), `0778d34` (GREEN). **Verificado real**: cerrado con Cmd+Q en la Mac de 13", ambas marcas quedaron en `~/Library/Logs/ZeroClick/zeroclick.log` | +1 |
| 2026-07-21 | AUDIT_13 (Act) | Corrección de 2 DEFECTOS del Gate H: `_error_inesperado` no distinguía origen lote/exportar (condición de carrera lógica sobre `_dialogo_lote` compartido) — commits `fe89d34` (RED), `4051fb8` (GREEN); 2 tests de H-05 contaminaban la `QSettings` de sesión compartida sin limpiar — fix incluido en `fe89d34`. De paso, 2 hallazgos de bajo costo de `refactor-planner` (imports locales redundantes de `Path`, nombre duplicado sin razón entre `app.py`/`main.py`) — commit `dea797a` | +1 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Final (6/6 SPECs + Act de AUDIT_13) | Delta |
|---------|:----------:|:------------------------------------:|:-----:|
| Tests | 102 | 133 | +31 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

## Auditorías

| Gate | Documento | Alcance | Veredicto |
|---|---|---|---|
| H | [AUDIT_13](../validate/AUDIT_13_2026-07-21_GATE_H_CIERRE_FASE_H.md) | H-01 a H-06 (los 6 SPECs de la fase) | APROBADO — 87.5%, 2 DEFECTOS corregidos con TDD dentro del gate. **Cierra la Fase H** |

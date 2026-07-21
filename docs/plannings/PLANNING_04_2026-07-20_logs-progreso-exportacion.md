# Planning 04 — Logs internos, progreso de renderizado y exportación flexible

**Fecha**: 2026-07-20
**Origen**: Solicitud directa del usuario tras el cierre de Sprint 06 (migración `src/` MVC), más un hallazgo colateral encontrado durante la investigación técnica de este planning (ver §Hallazgo colateral).
**Objetivo**: (1) Registro interno de lo que hace el sistema en segundo plano (procesos `darktable-cli`, lotes, errores). (2) Progreso del preview más intuitivo: qué módulos se están aplicando, con un indicador honesto de avance. (3) Evaluar y, si procede, implementar una forma real de acelerar el renderizado. (4) Exportar una foto individual, en múltiples formatos. (5) Elegir la carpeta de exportación desde la UI. (6) Elegir la resolución de exportación desde la UI.
**Metodología**: SDD / CDAID v2, protocolo completo (el proyecto ya tiene arquitectura en capas desde el Sprint 02). Antes de proponer alcance se ejecutó un **spike de investigación técnica real contra `darktable-cli`** (no solo lectura de código) — ver hallazgos abajo, son la base de las decisiones D2 y D3.

## Hallazgo colateral (bug activo, fuera del alcance original de esta conversación)

`tests/test_ui_visor.py` tenía 3 tests (`test_visor_carga_original_sincronicamente`,
`test_visor_original_no_decodificable_muestra_aviso`, y el preexistente
`test_visor_solicita_preview`) que construían su `Look` con
`look_escena("natural")` / `look_escena("profundo")` y luego hacían
`look.xmp_raw.write_bytes(b"xmp_raw")` — **estas rutas resuelven contra
`src/assets/presets/`, el directorio real del proyecto, no un `tmp_path`
aislado**. Cada corrida de la suite pytest sobrescribía
`natural_{raw,jpg}.xmp` y `profundo_{raw,jpg}.xmp` con 7-9 bytes de basura,
dejando esas dos escenas rotas hasta regenerarlas a mano con
`python3 -m model.presets`. Se detectó al verificar `--verbose` de
`darktable-cli` para este mismo planning (error real: `can't open XMP file`,
archivo de 7 bytes). **Ya corregido** (fuera del ciclo normal de aprobación
de este Planning, por ser un bug de correctness activo, no una mejora): los
3 tests ahora usan un `Look` con XMPs en `tmp_path`, mismo patrón que
`test_motor_previews.py::_mock_look`.

## Investigación técnica previa (spike ejecutado contra `darktable-cli` 5.6 real)

| Pregunta | Método | Resultado |
|---|---|---|
| ¿`--verbose` da progreso en vivo por módulo? | Captura de stdout con timestamp por línea durante un render real | **No.** Los ~6.5s de procesamiento son una caja negra; la lista `●  <módulo>` se imprime toda de golpe (12ms de diferencia entre líneas) justo antes del mensaje final `[export_job] exported to`. No sirve para barra de progreso incremental. |
| ¿La resolución del preview afecta el tiempo? | Mismo render a 300/720/1080px, tiempo real medido | **No, negligible** (7.2–7.4s en los tres casos). Confirma lo ya documentado en README §6.7: el costo es el arranque del binario, no los píxeles. Bajar la resolución del preview **no** es una palanca útil. |
| ¿Procesar varias fotos en una sola invocación amortiza el arranque? | `darktable-cli <carpeta_con_2_fotos> <carpeta_salida>` con sidecars `<archivo>.<ext>.xmp` por foto, vs. 2 invocaciones separadas | **Sí, y respeta el XMP de cada foto** (verificado visualmente y con el mismo output que la invocación individual). 2 fotos en 1 llamada: 10.76s total (foto 2 lista a los 10.02s, es decir ~3.4s marginales, no otros ~6.5s). Es la palanca real para acelerar lotes. |
| ¿`--out-ext` soporta formatos reales más allá de JPEG? | Export real a `png`/`tiff`/`webp` sobre la misma foto | **Sí, los tres funcionan** y generan archivos válidos. Detalle a manejar: darktable **agrega** la extensión al nombre dado (`foto.jpg` + `--out-ext png` → `foto.jpg.png`), no la reemplaza — el código debe pasar el nombre base sin extensión. |

## Decisiones Arquitectónicas

| # | Decisión | Razón | Alternativa descartada |
|---|----------|-------|------------------------|
| D1 | Logging con **`logging` de stdlib** (`RotatingFileHandler`), no una librería externa | Consistente con la filosofía "cero dependencias fuera de stdlib en `model/`" ya establecida (README §2); rotación evita crecimiento sin límite | `structlog`/`loguru` — dependencia nueva para un caso de uso que stdlib cubre completo |
| D2 | Progreso del visor = **lista de módulos activos calculada al instante desde el `Look`/`Escena`** (sin esperar a darktable) + **indicador indeterminado** (o contador de tiempo transcurrido), **nunca un porcentaje inventado** | El spike confirmó que darktable-cli no expone progreso real incremental; un porcentaje falso (p. ej. basado en tiempo promedio histórico) puede quedar visualmente "trabado" si una escena tarda más de lo estimado, y contradice la cultura del proyecto de no inventar datos (mismo espíritu que "nunca escalar hacia arriba", README §4) | Porcentaje estimado por tiempo promedio — descartado por poder mentir; parsear `--verbose` en vivo — descartado, no llega incremental, solo al final |
| D3 | Optimización de renderizado: **agrupar fotos en una sola invocación de `darktable-cli` por look**, aplicado a **Procesar Lote** únicamente | Ganancia medida y real (~3.4s marginales vs. ~6.5s por foto) allí donde hay más de una foto a la vez. El preview interactivo del visor (una foto, un look, a la vez) **no tiene lote que agrupar** — el spike no encontró forma de bajar su piso de ~6.5s sin un enfoque distinto (ver Hallazgos Diferidos) | Mantener un proceso "caliente" de darktable — no soportado por `darktable-cli` (herramienta de un solo uso, sin modo servidor) |
| D4 | Exportación multi-formato vía `--out-ext`, con `Tamano` extendido con un campo `formato` (default `"jpg"`, retrocompatible) | Ya soportado por darktable-cli nativamente, sin reprocesar ni convertir con una librería de imágenes aparte | Convertir con Pillow después de exportar JPEG — doble trabajo, pérdida de calidad en la reconversión, y sí sumaría una dependencia nueva |
| D5 | Carpeta de exportación seleccionable vía `QFileDialog.getExistingDirectory`, recordada entre sesiones con `QSettings` (nativo de Qt, sin dependencia nueva) | Mismo patrón ya usado para "Abrir Carpeta" en el selector; `QSettings` es justo para esto (preferencias de usuario persistentes) | Un archivo de config propio (`.json`/`.toml`) — reinventa lo que Qt ya da |
| D6 | Resolución de exportación: exponer en la UI los **dos perfiles ya existentes y probados** (`SOCIAL` 1080×1920 q88, `COMPLETO` resolución original q95) vía un selector simple, en vez de campos de ancho/alto libres | El CLI ya soporta ambos (`--completo`); la UI hoy tiene `SOCIAL` fijo a fuego en `_procesar_lote()` — es una desconexión, no una feature nueva. Reusa `Tamano` tal cual, sin tocar la política de "nunca escalar hacia arriba" ya validada (README §4) | Ancho/alto libres a mano — abre la puerta a que el usuario pida un tamaño mayor al original (upscale), contradiciendo la política ya establecida; se puede evaluar después como modo avanzado explícito, no en este ciclo |

## Alcance (Fase G)

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Riesgo |
|----|----------|-------------------|:--------:|:------:|
| G-00 | Arreglar la corrupción de XMP reales por los tests — **`[x]` hecho, 2026-07-20** | `Look` con rutas en `tmp_path` vía un helper `_mock_look()`, mismo patrón que `test_motor_previews.py::_mock_look` | Bajo | Bajo |
| G-01 | Sistema de logs internos — **`[x]` hecho, 2026-07-20** (completado tras [AUDIT_11](../validate/AUDIT_11_2026-07-20_GATE_G2_LOGS_Y_EXPORTACION.md)) | `src/utils/logging_config.py`: `RotatingFileHandler` (5MB × 3 backups) a un directorio de logs por SO (macOS: `~/Library/Logs/ZeroClick/`) + handler de consola para el CLI interactivo. Reemplaza los `print()` informativos de `ejecutar_lote`/`procesar_imagen` por `logger.info/error`, sin quitarle salida al CLI. Registra: cada invocación de `darktable-cli` (**comando** ✓ en error, **duración** ✓, **código de salida** ✓ en error), inicio/fin de lote (conteo) ✓, errores capturados ✓, **arranque** de la app ✓ (marca de sesión); **cierre** de la app ✗ diferido → DIF-04-06. Conectado en `main()` (CLI) y `iniciar_app()` (GUI) | Medio | Bajo |
| G-02 | Progreso intuitivo en el visor — **`[x]` hecho, 2026-07-20** | `modulos_de_look(look, entrada) -> list[str]` en `model/orquestador.py` traduce los campos activos de la `Escena` (o la base neutra + `lut3d` de una película) a nombres legibles, distinguiendo RAW/JPG; `VisorComparativo` los muestra bajo "Generando preview..." apenas se encola el trabajo. `lbl_estado`/`barra_progreso` (nueva) pasan a modo indeterminado (`setRange(0,0)`) mientras genera, sin `%` fabricado. **No implementado**: el contador de segundos transcurridos — la SPEC lo marcaba como alternativa ("indeterminada... **o** contador"), la barra indeterminada ya satisface el criterio por sí sola | Medio | Bajo |
| G-03 | Renderizado de lotes más ágil — **`[x]` hecho, 2026-07-20** | `_ejecutar_grupo()` (nueva) agrupa los trabajos de `ejecutar_lote()` por `look.slug` e invoca `darktable-cli` una sola vez por grupo, modo carpeta con sidecars `<archivo>.<ext>.xmp`. `MAX_WORKERS` paraleliza entre *grupos*, no entre fotos de un mismo grupo. **Verificación real** (spike propio + post-implementación): misma foto duplicada con sidecars `natural`/`bn` en una sola invocación produjo una salida a color y otra en blanco y negro — sin contaminación cruzada; confirmado también con la `ejecutar_lote()` real (3 fotos, 2 looks) y con el flujo completo de la UI | Alto | Medio (cambia la forma de invocar el motor; necesita gate + verificación real con darktable-cli antes de cerrar, como en Sprints previos) |
| G-04 | Exportar una foto individual, en varios formatos — **`[x]` hecho, 2026-07-20** | `Tamano` gana campo `formato: str = "jpg"`; `procesar_imagen()` pasa `--out-ext` cuando `formato != "jpg"` y arma el nombre base sin extensión. Botón "Exportar foto actual" en `ZeroClickApp` (reusa `procesar_imagen()` directo, sin pasar por `ejecutar_lote`) + combo de formato (JPEG/PNG/TIFF). **Hallazgo empírico**: darktable-cli reconoce `tif` (3 letras) en `--out-ext`, no `tiff` — con "tiff" el proceso termina en código 0 sin escribir archivo (descartado en silencio); el combo usa "tif" como dato interno | Medio | Bajo |
| G-05 | Selección de carpeta de exportación — **`[x]` hecho, 2026-07-20** | Botón junto a "Procesar Lote" (`QFileDialog.getExistingDirectory`), guardado en `QSettings`; `_procesar_lote()` usa la carpeta elegida (default: `DIR_SALIDA` si nunca se eligió una) | Bajo | Bajo |
| G-06 | Selección de resolución de exportación — **`[x]` hecho, 2026-07-20** | `QComboBox` "Redes (1080×1920)" / "Completa (resolución original)" junto al botón de Procesar Lote, mapeado a `SOCIAL`/`COMPLETO` de `model.orquestador`; se pasa a `ejecutar_lote()` en vez del `SOCIAL` fijo anterior | Bajo | Bajo |

**Fase G cerrada, 2026-07-20**: los 6 SPECs implementados y auditados con el
protocolo de 8 puntos (G-01/G-05/G-06 en [AUDIT_11](../validate/AUDIT_11_2026-07-20_GATE_G2_LOGS_Y_EXPORTACION.md),
G-02/G-03/G-04 en [AUDIT_12](../validate/AUDIT_12_2026-07-20_GATE_G3_CIERRE_FASE_G.md)).
Sprint 08 COMPLETADO.

## Análisis de Riesgos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| G-03 cambia la forma en que se invoca darktable-cli para lotes — puede introducir un bug de aplicación de XMP incorrecto por foto | Fotos procesadas con el look equivocado, silencioso | El spike ya verificó (visual + comparación) que el modo carpeta con sidecars respeta el XMP por archivo; aun así, el Sprint que ejecute G-03 debe repetir esa verificación visual contra el motor real antes de cerrar el gate, no solo confiar en este spike |
| El piso de ~6.5s del preview interactivo (visor, una foto a la vez) no baja con G-03 | El usuario puede seguir esperando esa latencia al cambiar de foto/look en la UI, y esto podría no cumplir la expectativa de "mucho más ágil" | Comunicarlo explícito en el Sprint: G-03 acelera lotes, no el preview interactivo de una sola foto; dejar la exploración de ese caso como hallazgo diferido (ver abajo), no prometerlo en este ciclo |
| Logs con datos sensibles (rutas con nombres de archivo personales) | Bajo, pero los logs son locales, no se suben a ningún lado | Los logs viven en el directorio de logs del usuario (no en el repo, no gitignored porque nunca entran al repo); no se registra contenido de imagen, solo rutas y metadatos de proceso |

## Hallazgos Diferidos

| ID | Hallazgo | Razón |
|----|----------|-------|
| DIF-04-01 | Acelerar el preview **interactivo de una sola foto** (no lote) por debajo del piso de ~6.5s | Requeriría investigar si `darktable` (el binario completo, no `-cli`) soporta algún modo headless con proceso persistente/librería cacheada entre llamadas — no confirmado, spike propio y separado, mayor riesgo/incertidumbre que el resto de este planning |
| DIF-04-02 | Formatos adicionales de exportación no probados en el spike (EXR, J2K, PPM/PFM) | El spike solo verificó png/tiff/webp, que ya cubren el caso de uso pedido; ampliar la lista es trivial si se pide, no bloquea G-04 |
| DIF-04-03 | Rotar/enviar logs a un servicio externo (Sentry, etc.) | Fuera de la filosofía de un solo autor sin infraestructura externa; los logs locales rotados ya cubren "qué hizo el sistema en segundo plano" |
| DIF-04-04 | Refactorizar `app.py` para extraer el `threading.Thread` de la capa visual (SRP MVC) | Delegar la orquestación asíncrona a un objeto en `src/controller/` (hallazgo diferido Gate G1) |
| DIF-04-05 | Extraer el código CLI (`cmd_*` y `main()`) fuera de `model/orquestador.py` | Para limpiar las llamadas a `print` de la capa de modelo (hallazgo diferido Gate G1) |
| DIF-04-06 | Registrar el **cierre** de la app en el log (el arranque ya se registra) | Requiere enganchar `QApplication.aboutToQuit`, que no cubre terminación abrupta (crash, SIGKILL): una marca de cierre que a veces falta puede engañar más que ayudar al diagnosticar. Decidir primero si se quiere "cierre limpio" explícito o una heurística de sesión huérfana (Gate G2, AUDIT_11) |
| DIF-04-07 | Robustez de E/S: `configurar_logging()` y `_procesar_lote()` no capturan `OSError` al crear directorios | Si el directorio de logs o la carpeta de salida no se pueden crear (permisos, disco lleno, ruta de `QSettings` ya borrada), la excepción sube sin mensaje al usuario. Riesgo bajo en uso normal, pero relevante para el `.app` distribuido. Hallazgo de `security-scanner` en Gate G2 (AUDIT_11) |
| DIF-04-08 | Validar la carpeta de `QSettings` al restaurarla | Hoy se restaura sin comprobar que siga existiendo o sea escribible; el fallo aparece recién al procesar. Hallazgo de `security-scanner` en Gate G2 (AUDIT_11) |
| DIF-04-09 | Extraer `_flags_comunes(tamano, configdir)` para eliminar ~12 líneas de flags de `darktable-cli` duplicadas entre `procesar_imagen()` y `_ejecutar_grupo()` | Duplicación real pero de infraestructura (no política de negocio); confirmada de forma convergente por 3 sub-agentes en Gate G3 (AUDIT_12), pero de bajo riesgo si diverge |
| DIF-04-10 | Validar `Tamano.formato` contra una whitelist en `__post_init__` | Hoy no es explotable (la UI solo ofrece 3 valores fijos), pero un valor inválido pasado programáticamente falla tarde (`ValueError` de `Path.with_suffix`) en vez de fallar claro en el constructor, como pide la Regla 7 de CLAUDE.md. Hallazgo de `security-auditor` en Gate G3 (AUDIT_12) |
| DIF-04-11 | `_exportar_foto_actual()` no captura excepciones dentro de su `tarea()` en hilo — mismo patrón preexistente que `_procesar_lote()` (DIF-04-04) | Si `procesar_imagen` lanza, el hilo muere en silencio y el botón queda deshabilitado sin aviso al usuario. Comparte causa raíz con DIF-04-04: resolver ambos juntos al extraer la orquestación asíncrona a `controller/`. Hallazgo de `code-reviewer` en Gate G3 (AUDIT_12) |

## Esfuerzo Total

| Item | Esfuerzo estimado |
|------|:-----------------:|
| G-00 — bugfix tests | Trivial — ya hecho, no cuenta en el sprint |
| G-01 — logs internos | 1 SPEC |
| G-02 — progreso del visor | 1 SPEC |
| G-03 — renderizado ágil (lotes) | 1-2 SPECs (el más incierto) |
| G-04 — exportación individual/multi-formato | 1 SPEC |
| G-05 — carpeta de exportación | 1 SPEC (chico) |
| G-06 — resolución de exportación | 1 SPEC (chico) |
| **Total** | **~1 sprint** (Sprint 08) |

## Orden de ejecución recomendado (evaluación estratégica)

1. **G-00** ya resuelto (era un bug activo, no una mejora — no esperó a la aprobación de este Planning).
2. **G-01** (logs) primero de lo pendiente — es infraestructura: G-03 necesita medir honestamente el antes/después de agrupar invocaciones, y eso es mucho más fácil con logging estructurado que con `print()` suelto.
3. **G-05** y **G-06** (carpeta y resolución de exportación) — ambos chicos, sin riesgo, sobre la misma zona de la UI (`_procesar_lote()`); conviene hacerlos juntos para no tocar ese método dos veces por separado. Da una victoria rápida temprano.
4. **G-02** (progreso del visor) — mejora de UX sobre código ya existente (`VisorComparativo`, `DialogoProgreso`), sin tocar el motor de procesamiento.
5. **G-04** (exportación individual/multi-formato) — feature nueva, moderada, independiente del resto; comparte el selector de resolución de G-06 y puede reusarlo.
6. **G-03** (renderizado ágil) al final — es el de mayor riesgo y el que más toca el núcleo (`ejecutar_lote`); conviene hacerlo con G-01 ya dando visibilidad real y con el resto del sprint ya estable, para no arriesgar todo el ciclo si necesita iteración.

**Siguiente paso inmediato**: aprobar este Planning con el usuario, abrir `SPRINT_08` con los SPECs de G-01 en adelante en ese orden (G-00 ya cerrado).

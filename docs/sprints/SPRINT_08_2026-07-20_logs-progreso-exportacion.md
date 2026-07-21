# Sprint 08 — Logs internos, progreso de renderizado y exportación flexible

**Fecha inicio**: 2026-07-20
**Fecha cierre**: 2026-07-20
**Estado**: COMPLETADO — ver [AUDIT_12](../validate/AUDIT_12_2026-07-20_GATE_G3_CIERRE_FASE_G.md)
**Objetivo**: Registro interno del procesamiento en segundo plano, progreso
intuitivo en el visor (módulos aplicados + indicador honesto), evaluación y
mejora del renderizado de lotes, exportación individual multi-formato, y
selección de carpeta/resolución de exportación desde la UI.
**Planning**: `docs/plannings/PLANNING_04_2026-07-20_logs-progreso-exportacion.md` — Fase G
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 08 (Fase G): `[██████████████████████████████████████████]` 100% (6/6 SPECs) — **COMPLETADO**
(G-00 ya resuelto fuera de este sprint, no cuenta en el total — ver Planning 04)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| G-01 — Logs internos | 1 | 1 |
| G-05/G-06 — Carpeta y resolución de exportación | 1 | 1 |
| G-02 — Progreso intuitivo del visor | 1 | 1 |
| G-04 — Exportación individual multi-formato | 1 | 1 |
| G-03 — Renderizado de lotes más ágil | 1 | 1 |

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 60 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-20 | SPEC-S08-G01 | Sistema de logs internos (`utils/logging_config.py`, integrado en `ejecutar_lote`/`procesar_imagen`/`main()`/`iniciar_app()`) — commits `a0819f8` (RED), `25ade07` (GREEN) | +7 |
| 2026-07-20 | SPEC-S08-G05-G06 | Carpeta de salida (`QFileDialog`+`QSettings`) y resolución (`QComboBox` SOCIAL/COMPLETO) seleccionables en `_procesar_lote()` — commit `c980797` (RED), `3037fec` (GREEN) | +2 |
| 2026-07-20 | AUDIT_11 (Act) | Corrección de 3 DEFECTOS del Gate G2: éxito de `procesar_imagen` no registrado (DEBUG suprimido), tests escribiendo fuera de `tmp_path` vía `QSettings` real, y spec drift de G-01 — commits `8360d37`, `52ffbe3` | +4 |
| 2026-07-20 | SPEC-S08-G02 | `modulos_de_look()` + barra indeterminada en `VisorComparativo` — commit `2535f39` (RED), `74225d2` (GREEN), `9a4679c` (fix word-wrap tras verificación visual) | +11 |
| 2026-07-20 | SPEC-S08-G04 | `Tamano.formato` + `--out-ext` en `procesar_imagen` — commit `2682f9c` (RED), `5c1db8f` (GREEN modelo); botón "Exportar foto actual" + combo JPEG/PNG/TIFF en `ZeroClickApp`, reusa `procesar_imagen()` directo sin pasar por `ejecutar_lote` — commit `2ad9e80` (RED+GREEN UI) | +8 |
| 2026-07-20 | SPEC-S08-G03 | `_ejecutar_grupo()`: agrupa `ejecutar_lote()` por `look.slug`, una invocación de `darktable-cli` en modo carpeta por grupo (sidecars `<archivo>.<ext>.xmp`), `MAX_WORKERS` paraleliza entre grupos — commit `d7e8e35` (RED+GREEN) | +10 |
| 2026-07-20 | AUDIT_12 (Act) | Corrección de 1 DEFECTO del Gate G3: `_ejecutar_grupo()` no limpiaba `dir_grupo` en caminos de excepción (preparación del grupo o movido final) — más deduplicación del aviso de dimensiones y nombrado de la constante de timeout — commit `299abbb` | +2 |

## Auditorías

| Gate | Documento | Alcance | Veredicto |
|---|---|---|---|
| G1 | [AUDIT_10](../validate/AUDIT_10_2026-07-20_GATE_G1_LOGS_Y_EXPORTACION.md) | G-01, G-05, G-06 | APROBADO — **superada por AUDIT_11**: auditó contra un enunciado de SPEC ya recortado y no ejecutó los criterios, por lo que declaró 0 defectos donde había 3 |
| G2 | [AUDIT_11](../validate/AUDIT_11_2026-07-20_GATE_G2_LOGS_Y_EXPORTACION.md) | G-01, G-05, G-06 (re-auditoría) | APROBADO — 87.5%, 3 DEFECTOS corregidos con TDD dentro del gate. No cerró la Fase G (faltaban G-02/G-03/G-04) |
| G3 | [AUDIT_12](../validate/AUDIT_12_2026-07-20_GATE_G3_CIERRE_FASE_G.md) | G-02, G-03, G-04 | APROBADO — 87.5%, 1 DEFECTO corregido con TDD dentro del gate. **Cierra la Fase G** (6/6 SPECs) |

## Métricas de Verificación

| Métrica | Pre-Sprint | Final (6/6 SPECs + Act de AUDIT_12) | Delta |
|---------|:----------:|:-----------:|:-----:|
| Tests | 60 | 102 | +42 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

**Cierre**: los 6 SPECs de la Fase G están implementados y auditados de punta
a punta — ver tabla de Auditorías arriba (G1/G2 en AUDIT_11, G3 en AUDIT_12).

---

## SPEC-S08-G01: Sistema de logs internos

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 04, D1, G-01 |
| **Archivos** | `src/utils/logging_config.py` (nuevo), `src/model/orquestador.py`, `src/view/main.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` hecho — 2026-07-20 |

**Cambios requeridos**:
1. `configurar_logging() -> logging.Logger` en `src/utils/logging_config.py`: `RotatingFileHandler` (5MB × 3 backups) apuntando al directorio de logs del SO (macOS: `~/Library/Logs/ZeroClick/`), más un `StreamHandler` a stdout para el uso interactivo del CLI.
2. `ejecutar_lote()` y `procesar_imagen()` (`model/orquestador.py`) reemplazan sus `print()` informativos por llamadas al logger (`info` para éxito, `warning`/`error` para fallos), sin quitar la salida visible del CLI.
3. `iniciar_app()` (`view/main.py`) y `main()` (CLI) llaman a `configurar_logging()` una vez al arranque.

**Criterios de aceptación**:
- [x] `configurar_logging()` crea el directorio de logs si no existe y devuelve un logger configurado con rotación.
- [x] Una invocación de `procesar_imagen()` (mockeada en test) deja un registro `info`/`error` según el resultado.
- [x] El CLI sigue imprimiendo a stdout igual que antes (no se pierde salida interactiva).

**Verificación real**: lote de 1 foto contra `darktable-cli` real — el mensaje
"Iniciando lote...", "[OK] ..." y "Finalizado..." aparecieron idénticos en
consola y en `~/Library/Logs/ZeroClick/zeroclick.log` (con timestamp/nivel
además en el archivo).

---

## SPEC-S08-G05-G06: Carpeta y resolución de exportación seleccionables

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 04, D5, D6, G-05, G-06 |
| **Archivos** | `src/view/app.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` hecho — 2026-07-20 |

**Cambios requeridos**:
1. Botón "Elegir carpeta de salida" junto a "Procesar lote"; usa `QFileDialog.getExistingDirectory`, guarda la elección en `QSettings` (clave `carpeta_salida`), default `DIR_SALIDA` si nunca se eligió.
2. `QComboBox` con "Redes (1080×1920)" / "Completa (resolución original)", mapeado a `SOCIAL`/`COMPLETO` de `model.orquestador`.
3. `_procesar_lote()` usa la carpeta y el tamaño elegidos en vez de `DIR_SALIDA`/`SOCIAL` fijos.

**Criterios de aceptación**:
- [x] Elegir una carpeta distinta hace que `_procesar_lote()` escriba ahí (verificable inyectando la carpeta en el test, sin diálogo real).
- [x] Elegir "Completa" pasa `COMPLETO` a `ejecutar_lote()` en vez de `SOCIAL`.
- [x] Sin ninguna elección explícita, el comportamiento por defecto es idéntico al actual (retrocompatible).

**Verificación real**: `python -m src` con captura de pantalla — el combo
"Redes (1080×1920)" y el botón "Elegir carpeta de salida..." aparecen bien
ubicados sobre "Procesar lote". Se confirmó además que `QSettings` no crea
ningún archivo en disco con una simple lectura (solo al elegir carpeta de
verdad), así que instanciar `ZeroClickApp` en tests no toca preferencias
reales de la máquina.

---

## SPEC-S08-G02: Progreso intuitivo en el visor

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 04, D2, G-02 |
| **Archivos** | `src/model/orquestador.py` (o `presets.py`), `src/view/visor.py`, `src/view/progreso.py` |
| **Prioridad** | P2 |
| **Estado** | `[x]` hecho — 2026-07-20 |

**Cambios requeridos**:
1. `modulos_de_look(look, entrada) -> list[str]`: traduce los campos activos de una `Escena` (o la base neutra + lut3d de una película) a nombres legibles. Firma final toma también `entrada` (no solo `look`) para distinguir RAW/JPG — necesario porque reducción de ruido y mapeo de tonos solo aplican a RAW.
2. `VisorComparativo.cargar_preview()` muestra esa lista bajo "Generando preview..." apenas se encola el trabajo.
3. Barra de progreso indeterminada (`setRange(0,0)`) en vez de porcentaje inventado. **No implementado**: el contador de segundos transcurridos (alternativa "o" en el enunciado original, no un requisito adicional).

**Criterios de aceptación**:
- [x] `modulos_de_look()` devuelve nombres legibles para al menos 2 escenas con distinta combinación de módulos activos.
- [x] El label de estado del visor incluye la lista de módulos al iniciar `cargar_preview()`, antes de que termine el procesamiento.
- [x] Ningún string en el código nuevo muestra un `%` de avance fabricado.

**Verificación real**: `python -m src` con captura de pantalla contra `darktable-cli`
real, escena "oceano" — el label mostró "Generando preview... (Eliminación de
neblina, Ecualizador de tono, Contraste local, Velvia (saturación selectiva),
Balance de color)" con la barra en modo indeterminado (azul, sin tope), y al
completar pasó a modo determinado (0,1). Se corrigió además un `setWordWrap`
faltante detectado en esa misma verificación visual (el texto se cortaba).

---

## SPEC-S08-G04: Exportación individual multi-formato

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 04, D4, G-04 |
| **Archivos** | `src/model/orquestador.py` (`Tamano`, `procesar_imagen`), `src/view/app.py` |
| **Prioridad** | P2 |
| **Estado** | `[x]` hecho — 2026-07-20 |

**Cambios requeridos**:
1. `Tamano` gana campo `formato: str = "jpg"` (retrocompatible).
2. `procesar_imagen()` pasa `--out-ext <formato>` a darktable-cli cuando `formato != "jpg"`, y arma el nombre base de salida sin extensión (darktable la agrega, no la reemplaza — ver Planning 04, spike).
3. Acción "Exportar foto actual" en la UI (reusa `procesar_imagen()` directo, no pasa por `ejecutar_lote`) + combo de formato (JPEG/PNG/TIFF).

**Criterios de aceptación**:
- [x] `Tamano(formato="png")` produce un comando con `--out-ext png` (verificable interceptando el comando construido, sin llamar a darktable real).
- [x] El comportamiento default (`formato="jpg"`) es idéntico al actual — sin `--out-ext`.
- [x] La UI puede exportar la foto seleccionada sin tener que cargar/seleccionar toda una carpeta como lote.

**Verificación real**: script en el scratchpad contra `darktable-cli` real (no
mockeado) exportando la misma foto en jpg/png/tif — los tres produjeron archivo
con los magic bytes correctos (`\xff\xd8\xff`, `\x89PNG`, `II*\x00`). Se
encontró un hallazgo empírico: `--out-ext tiff` (4 letras) termina en código 0
pero **no escribe archivo** — darktable-cli solo reconoce `tif` (3 letras) como
extensión de formato registrada; con "tiff" el plugin de imageio no matchea
ninguno y el módulo se descarta en silencio (mismo patrón de la Regla 1 de
CLAUDE.md, aplicado aquí a nombres de formato en vez de bytes de struct). El
combo de la UI usa `"tif"` como dato interno (la etiqueta visible sigue siendo
"TIFF"), con guarda de regresión en `test_combo_formato_usa_tif_no_tiff`.
Captura de pantalla confirmó además la ubicación correcta de "Exportar foto
actual" y el combo de formato sobre "Procesar lote".

---

## SPEC-S08-G03: Renderizado de lotes más ágil

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 04, D3, G-03 |
| **Archivos** | `src/model/orquestador.py` (`ejecutar_lote`, `_ejecutar_grupo` nueva) |
| **Prioridad** | P3 (mayor riesgo, se ejecuta último) |
| **Estado** | `[x]` hecho — 2026-07-20 |

**Cambios requeridos**:
1. Agrupar los trabajos de `ejecutar_lote()` por `look.slug`.
2. Por cada grupo, invocar `darktable-cli` una sola vez sobre una carpeta temporal con sidecars `<archivo>.<ext>.xmp` por foto (patrón verificado en el spike de Planning 04), en vez de un proceso por foto.
3. `MAX_WORKERS` sigue paralelizando entre grupos (looks distintos), no entre fotos de un mismo grupo.
4. Verificación visual real contra darktable-cli antes de cerrar el gate (no solo confiar en el spike del planning) — obligatorio por el riesgo P3 anotado.

**Criterios de aceptación**:
- [x] Un lote con 2 looks distintos produce exactamente 2 invocaciones a darktable-cli (mockeado en test), no una por foto.
- [x] Cada foto procesada tiene el look correcto aplicado (verificado visualmente contra darktable-cli real, no solo mockeado).
- [x] El callback `al_completar` sigue disparando una vez por foto, con el mismo contrato que hoy (no rompe `_on_progreso_foto` de la UI).

**Spike propio (obligatorio por P3, no solo confiar en el de Planning 04)**:
antes de implementar se corrió un spike independiente contra `darktable-cli`
real en modo carpeta. Hallazgo relevante: el mensaje `"no XMP sidecar file...
using default settings"` que imprime darktable-cli al arrancar en modo carpeta
es enganoso — **no** significa que ignore los sidecars por archivo. Se
confirmó comparando hashes (misma foto duplicada, sidecars distintos → salidas
con hash distinto entre sí y distinto de la salida sin ningún sidecar) y, de
forma concluyente, aplicando `natural` a una copia y `bn` (blanco y negro) a otra
copia de la **misma** foto en una sola invocación: la salida `bn` quedó en
blanco y negro, la `natural` a color — sin contaminación cruzada. También se
confirmó que darktable sigue symlinks sin problema (evita copiar RAWs pesados)
y que en modo carpeta el nombre de salida es `<stem>.<out-ext-o-jpg>`
(reemplaza la extensión, a diferencia del modo de un solo archivo que la
agrega).

**Verificación real post-implementación**: se corrió la `ejecutar_lote()` real
(no mockeada) con 3 fotos —2 con look "natural", 1 con look "bn"— desde la
misma foto fuente duplicada. Resultado: 2 invocaciones de `_ejecutar_grupo`
(una por look), `ok=3 errores=0`, y las 3 salidas inspeccionadas visualmente:
las 2 "natural" a color, la "bn" en blanco y negro. Se corrió también el flujo
completo de la UI (`ZeroClickApp._procesar_lote()` real, sin mockear
`ejecutar_lote`) con 2 fotos reales: terminó con "2 correctas, 0 con error" y
captura de pantalla confirmando el diálogo de cierre correcto.

**Nota sobre la ganancia de velocidad**: el spike aislado (bash directo, sin
overhead de Python) reprodujo el ~48% de ganancia documentado en Planning 04
(10-11s para 2 fotos en 1 invocación vs ~13-15s en 2 invocaciones separadas).
Una medición end-to-end posterior mostró una ganancia menor (~12%) por
contaminación de caché de disco entre mediciones secuenciales en el mismo
script (el proceso que corre primero deja caliente el caché de LUTs/ICC para
el segundo) — no se considera representativa; la amortización real del
arranque de darktable-cli está confirmada por el spike aislado y por
Planning 04.

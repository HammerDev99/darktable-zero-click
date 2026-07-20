# Planning 02 — Aplicación de escritorio con previsualización en tiempo real

**Fecha**: 2026-07-19
**Origen**: Hallazgo diferido `DIF-01` del [Planning 01](PLANNING_01_2026-07-19_arquitectura-zeroclick.md) (ciclo PDCA: los diferidos alimentan el siguiente planning)
**Objetivo**: Aplicación de escritorio para macOS (con ruta a Windows) que permita seleccionar fotos, elegir escena o película, **previsualizar el resultado en tiempo casi-real** y exportar — sin tocar la línea de comandos.
**Metodología**: SDD / CDAID v2 — a diferencia del script CLI, la app tendrá arquitectura en capas, por lo que aquí **sí aplican las convenciones de código completas** del framework (Result[T,E], DTOs frozen, pytest/ruff/mypy como quality gates).

## Estado Previo / Contexto

La base ya existe y está probada: el pipeline CLI es una librería Python pura
importable (README §8 documenta la API), con 8 escenas curadas y 295 películas.

| Métrica | Valor actual | Target app |
|---|:---:|:---:|
| Interfaz | CLI (terminal) | GUI nativa de escritorio |
| Selección de fotos | Carpeta fija `fotos_raw/` | Selector visual (carpeta o fotos sueltas) |
| Elección de look | Argumento de texto | Panel visual con búsqueda y miniaturas |
| Previsualización | Hojas de contacto HTML post-proceso | En la app, al hacer clic en un look |
| Tiempo hasta primer preview | N/A | < 6 s (foto nueva) |
| Cambio de look ya cacheado | N/A | < 0.5 s |
| Plataforma | macOS | macOS → luego Windows |
| Tests automatizados | 0 (script, divergencia justificada) | pytest en todo módulo nuevo |

**Restricción física conocida** (medida en Sprint 01): cada invocación de
`darktable-cli` tiene **~3–5 s de costo fijo de arranque**, independiente del
tamaño de la imagen. "Tiempo real" por lo tanto significa: *preview a baja
resolución + caché agresivo + cola de trabajos en paralelo*, no re-render por
movimiento de slider. La fidelidad es total (es el mismo motor que produce el
archivo final), a cambio de una latencia inicial por combinación foto+look.

## Decisiones Arquitectónicas

| # | Decisión | Razón | Alternativa descartada |
|---|----------|-------|------------------------|
| D1 | GUI: **PySide6** (Qt for Python, LGPL) | Reutiliza el 100% de la librería Python existente sin puentes; multiplataforma real (macOS/Windows/Linux); widgets maduros para grillas de imágenes; LGPL compatible con app cerrada | SwiftUI (mac-only, exigiría puente o reescritura); Electron/Tauri (IPC con Python, stack duplicado); Tkinter (insuficiente para galería de calidad) |
| D2 | Previews: **resolución reducida (~720 px) + caché en disco + cola cancelable** | El costo dominante es el arranque de darktable-cli, no los píxeles; cachear por (foto, look, mtime) hace instantánea la re-visita; generar especulativamente los looks vecinos mientras el usuario mira uno | Integrar libdarktable por FFI (no soportado, frágil); pipeline de preview propio aproximado (infiel al render final — la fidelidad es el valor del producto) |
| D3 | darktable sigue siendo **dependencia externa** (no se embebe) | Licencia GPL limpia (se invoca como binario, sin linkeo); el usuario instala darktable una vez; la app lo detecta y guía si falta | Embeber darktable (peso ~500MB, complejidad de licencia y actualización) |
| D4 | **Núcleo como paquete instalable** (`zeroclick/`) separado de la UI | La lógica probada (presets, películas, orquestación) se comparte entre CLI y app sin duplicar; la UI es una capa que consume la API | Copiar código a la app (dos fuentes de verdad, deriva garantizada) |
| D5 | Windows como **fase diferida con diseño anticipado** | La abstracción de plataforma (ruta del binario, `platform.system()`) se diseña desde la Fase A aunque se implemente después; evita re-arquitectura | Diseñar mac-only y portar después (retrofit costoso) |
| D6 | Concurrencia UI: **QThreadPool propio de Qt** para no bloquear la interfaz | El patrón `ejecutar_lote`/`procesar_imagen` ya es por-unidad; se envuelve en QRunnable con señales de progreso | asyncio (mezclar loops con Qt complica); hilos manuales (reinventar la cola) |

## Alcance

### Fase A — Núcleo como paquete multiplataforma ✅ COMPLETA

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Estado |
|----|----------|-------------------|:--------:|:------:|
| A-01 | Extraer la librería a paquete `zeroclick/` con `pyproject.toml` | Mover presets/peliculas/orquestación a módulos del paquete; el CLI actual pasa a ser un consumidor más | Medio | `[x]` |
| A-02 | Abstracción de plataforma para el binario | `detectar_darktable()`: macOS (`/Applications/...`), Windows (`C:\Program Files\darktable\bin\darktable-cli.exe`), PATH como fallback; error guiado si falta | Bajo | `[x]` |
| A-03 | Quality gates del framework | pytest (unit para resolución de looks, construcción de params, plataforma), ruff, mypy; convenciones Result[T,E] y DTOs frozen en API nueva | Medio | `[x]` |

**→ Ver [SPEC-S02-A1/A2/A3](../sprints/SPRINT_02_2026-07-19_nucleo-paquete.md) y
[AUDIT_04](../validate/AUDIT_04_2026-07-19_GATE_F1_NUCLEO-PAQUETE.md)
(APROBADO, 8/8 puntos SDD, protocolo completo).** Siguiente fase pendiente:
**Fase B — Motor de previsualización**.

### Fase B — Motor de previsualización ✅ COMPLETA

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Estado |
|----|----------|-------------------|:--------:|:------:|
| B-01 | Servicio de previews a baja resolución | Reusar `procesar_imagen` con bounds ~720 px y calidad ~80 | Bajo | `[x]` |
| B-02 | Caché en disco con invalidación | Clave: hash(foto path + mtime + look id + versión de params); LRU con tope de tamaño configurable | Medio | `[x]` |
| B-03 | Cola de trabajos cancelable con prioridad | Lo que el usuario está mirando va primero; generación especulativa de looks vecinos en segundo plano; cancelación al cambiar de foto | Alto | `[x]` |

**→ Ver [SPRINT_03](../sprints/SPRINT_03_2026-07-19_motor-previsualizacion.md) y
[AUDIT_05](../validate/AUDIT_05_2026-07-19_GATE_F2_MOTOR-PREVIEWS.md)
(APROBADO, 8/8 puntos SDD).** Siguiente fase pendiente:
**Fase C — Interfaz macOS (PySide6)**.

### Fase C — Interfaz macOS (PySide6) ✅ COMPLETA

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Estado |
|----|----------|-------------------|:--------:|:------:|
| C-01 | Selector de fotos | Abrir carpeta o arrastrar archivos; grilla de miniaturas con estado (pendiente/procesada); mostrar resolución de origen y badge de aviso si la fuente es menor al objetivo social | Medio | `[x]` |
| C-02 | Panel de looks | Dos pestañas: Escenas (8, con descripción) y Películas (295, con búsqueda difusa ya existente en `resolver_pelicula`) | Medio | `[x]` |
| C-03 | Visor comparativo | Antes/después (slider o toggle); indicador de "generando preview…" con la cola visible | Alto | `[x]` |
| C-04 | Procesamiento y progreso | Botón "Procesar lote" → barra por foto (envuelve `procesar_imagen` unidad a unidad); export social/completo; abrir carpeta al terminar | Medio | `[x]` |

**→ Ver [SPRINT_04](../sprints/SPRINT_04_2026-07-19_ui-macos.md) y
[AUDIT_06](../validate/AUDIT_06_2026-07-19_GATE_F3_UI-MACOS.md)
(APROBADO, 8/8 puntos SDD).** Siguiente fase pendiente:
**Fase D — Distribución macOS**.

### Fase D — Distribución macOS ✅ COMPLETA

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Estado |
|----|----------|-------------------|:--------:|:------:|
| D-01 | Empaquetado .app | briefcase o PyInstaller; darktable como prerequisito verificado al arranque | Medio | `[x]` |
| D-02 | Firma y notarización | Certificado de developer; notarización para Gatekeeper | Medio | `[x]` |

**→ Ver [SPRINT_05](../sprints/SPRINT_05_2026-07-19_distribucion.md) y
[AUDIT_07](../validate/AUDIT_07_2026-07-19_GATE_F4_DISTRIBUCION.md)
(APROBADO, 8/8 puntos SDD).** 

### Fase E — Windows (diferida, diseño ya anticipado en A-02)

| ID | Objetivo | Enfoque propuesto | Esfuerzo |
|----|----------|-------------------|:--------:|
| E-01 | Port funcional | Validar rutas/temp/OMP en Windows; reevaluar `opencl=FALSE` (el workaround cl2Metal es específico de macOS) | Medio |
| E-02 | Instalador | briefcase MSI o Inno Setup | Medio |

## Análisis de Riesgos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| Latencia percibida en primer preview (~3–5 s por arranque de darktable-cli) | UX se siente "lenta" | Baja resolución + caché + especulativos + indicador honesto de progreso; medir y exponer métrica |
| darktable no instalado o versión distinta a 5.6 | La app no funciona / params incompatibles | Chequeo al arranque (`--version`), diálogo guiado de instalación; los structs están anclados a 5.6 — validar versión y advertir |
| Cambios de struct en darktable futuro (5.8+) | Params descartados en silencio (el bug del AUDIT_01, de nuevo) | El chequeo de versión convierte el riesgo silencioso en advertencia explícita; regenerar constructores contra el nuevo source cuando toque |
| Windows sin probar hasta Fase E | Sorpresas de plataforma tardías | A-02 diseña la abstracción desde el día uno; CI podría correr tests de núcleo en runner Windows antes de la Fase E |
| Fotos RAW pesadas en preview | Previews lentos incluso a baja resolución | El costo medido es dominado por el arranque, no por los píxeles; si un RAW específico es lento, bajar más la resolución de preview |

## Hallazgos Diferidos

| ID | Hallazgo | Razón |
|----|----------|-------|
| DIF-02-01 | Edición de parámetros de escena desde la UI (sliders por módulo) | Rompe la filosofía Zero-Click en v1; evaluar como "modo avanzado" posterior |
| DIF-02-02 | Video (la Insta360 también graba video) | darktable no procesa video; requeriría otro motor (ffmpeg + LUTs) — planning propio |
| DIF-02-03 | Linux | PySide6 lo permitiría casi gratis, pero no hay caso de uso del autor todavía |

## Esfuerzo Total

| Fase | Items | Esfuerzo estimado |
|------|:-----:|:-----------------:|
| A — Núcleo paquete | 3 | 1 sprint |
| B — Motor previews | 3 | 1 sprint |
| C — UI macOS | 4 | 2 sprints |
| D — Distribución | 2 | 1 sprint |
| E — Windows (diferida) | 2 | 1 sprint |
| **Total (A–D)** | **12** | **~5 sprints** |

Orden de implementación: **A → B → C → D**, con gate de auditoría entre fases
(`docs/validate/AUDIT_NN_GATE_F{N}_*.md`). La Fase E se activa cuando A–D estén
aprobadas y exista necesidad real de Windows.

## Criterios de Éxito

- [ ] La app abre, detecta darktable (o guía su instalación) y carga la biblioteca de looks
- [ ] Seleccionar una foto y hacer clic en un look muestra preview fiel en < 6 s (primera vez) y < 0.5 s (cacheado)
- [ ] El preview es **idéntico en color** al archivo exportado final (mismo motor, misma receta)
- [ ] Procesar un lote de 6 fotos con progreso visible por foto, sin congelar la UI
- [ ] Export social (1080×1920 q88) y completo, seleccionables
- [x] Núcleo nuevo con pytest + ruff + mypy limpios (quality gates del framework) — `Sprint 02`, `AUDIT_04`
- [x] El CLI actual sigue funcionando idéntico (backward compat, P3) — `Sprint 02`, `AUDIT_04`
- [x] Ningún path del código nuevo asume macOS sin pasar por la abstracción de plataforma — `zeroclick/plataforma.py`, `Sprint 02`
- [ ] La UI muestra la resolución de cada foto y advierte visualmente cuando la fuente es menor al objetivo social (sin ampliar nunca — política no-upscale)

## SPECs listos para el Sprint 02 (Fase A)

El detalle SPEC con criterios verificables se emitirá al abrir el Sprint 02,
siguiendo el template. IDs reservados: `SPEC-S02-A1` (paquete `zeroclick/`),
`SPEC-S02-A2` (abstracción de plataforma), `SPEC-S02-A3` (quality gates + primeros
tests de contrato sobre los constructores de params — convertir los `assert` de
struct en tests pytest formales).

## SPECs listos para el Sprint 04 (Fase C)

El detalle SPEC con criterios verificables se emitirá al abrir el Sprint 04. 
IDs reservados:
- `SPEC-S04-C1` (Selector de fotos y arquitectura base PySide6)
- `SPEC-S04-C2` (Panel de looks)
- `SPEC-S04-C3` (Visor comparativo integrando ColaPreviews)
- `SPEC-S04-C4` (Procesamiento, barras de progreso y exportación)

## SPECs listos para el Sprint 05 (Fase D)

El detalle SPEC con criterios verificables se emitirá al abrir el Sprint 05.
IDs reservados:
- `SPEC-S05-D1` (Empaquetado de la aplicación en .app con PyInstaller)
- `SPEC-S05-D2` (Firma y notarización para macOS)

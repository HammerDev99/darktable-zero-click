# Sprint 04 — Fase C: Interfaz macOS (PySide6)

**Fecha inicio**: 2026-07-19
**Objetivo**: Implementar la interfaz gráfica de usuario en PySide6.
**Planning**: `docs/plannings/PLANNING_02_2026-07-19_app-escritorio.md` — Fase C
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 04 (Fase C): `[████████████████████████████████████████]` 100% (4/4 SPECs)

| Fase | Total | Completados |
|------|:-----:|:-----------:|
| C — UI macOS | 4 | 4 |

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 42 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-19 | SPEC-S04-C1 | Selector de fotos básico con alerta de upscale | +3 |
| 2026-07-19 | SPEC-S04-C2 | Panel de looks con Escenas y Películas | +3 |
| 2026-07-19 | SPEC-S04-C3 | Visor comparativo (concurrencia UI/Futures) | +2 |
| 2026-07-19 | SPEC-S04-C4 | Dialogo de progreso para lote (QDialog) | +2 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Post-Sprint | Delta |
|---------|:----------:|:-----------:|:-----:|
| Tests | 42 | 52 | +10 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

---

## SPEC-S04-C1: Selector de fotos

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase C |
| **Archivos** | `zeroclick/ui/selector.py`, `tests/test_ui_selector.py`, `zeroclick/ui/app.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Crear base para la aplicación PySide6.
2. Implementar un selector de fotos que permita abrir una carpeta y mostrar miniaturas (estado pendiente/procesada).
3. Mostrar resolución de origen y badge de aviso si la fuente es menor a 1080px (política no-upscale).

**Criterios de aceptación**:
- [x] Widget selector capaz de mostrar al menos una carpeta de fotos (RAW y JPG).
- [x] Detecta resoluciones menores a 1080px.
- [x] Tests usando `pytest-qt` garantizan instanciación y comportamiento básico.

---

## SPEC-S04-C2: Panel de looks

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase C |
| **Archivos** | `zeroclick/ui/panel_looks.py`, `tests/test_ui_panel_looks.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Implementar dos pestañas en PySide6: Escenas y Películas.
2. Poblar escenas desde `PRESETS` con descripción.
3. Poblar películas desde `listar_peliculas()`.

**Criterios de aceptación**:
- [x] Muestra las 8 escenas correctamente.
- [x] Permite buscar/filtrar las 294+ películas.
- [x] Tests usando `pytest-qt`.

---

## SPEC-S04-C3: Visor comparativo

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase C |
| **Archivos** | `zeroclick/ui/visor.py`, `tests/test_ui_visor.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Integrar `ColaPreviews` para generar preview cuando el usuario selecciona look + foto.
2. Mostrar un panel comparativo antes/después o único con el look.
3. Mostrar indicador de generación de preview.

**Criterios de aceptación**:
- [x] Encola trabajo al cambiar look/foto.
- [x] Cancela previos si cambia rápido de foto.
- [x] Tests de interacción con QThreadPool/ColaPreviews y UI.

---

## SPEC-S04-C4: Procesamiento y progreso

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase C |
| **Archivos** | `zeroclick/ui/progreso.py`, `tests/test_ui_progreso.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Botón "Procesar lote" en la interfaz.
2. Dialog/Widget con barra de progreso para el lote de imágenes usando señales de Qt.
3. Ejecutar procesamiento sin bloquear la UI principal.

**Criterios de aceptación**:
- [x] El UI principal no se congela durante el procesamiento.
- [x] La barra de progreso se actualiza emitiendo señales por cada foto procesada.
- [x] Tests unitarios en `pytest-qt`.

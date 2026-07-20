# docs/validate/ — Auditorías (fase Check/Act de CDAID)

Un archivo Markdown por auditoría. Sin fragmentación. Cada `AUDIT_*.md` contiene
la auditoría completa y sus correcciones (trazabilidad total).

## Convenciones

**Naming**: `AUDIT_{NN}_{YYYY-MM-DD}_{SLUG}.md`

## Adaptación del protocolo de 8 puntos a este proyecto

El protocolo SDD de 8 puntos (P1–P8) asume una app con arquitectura en capas
(DTOs, Result[T,E], DI container, patrones GoF). Este proyecto es un **script de
automatización headless**, así que varios puntos se clasifican como
`DIVERGENCIA JUSTIFICADA` por diseño, y el foco de auditoría se reubica en lo que
sí es crítico aquí: **corrección del contrato binario** (el struct del XMP coincide
con lo que darktable espera) y **corrección del resultado visual**.

| Punto original | Adaptación en este proyecto |
|---|---|
| P1 DTOs frozen | → **Contrato binario**: `assert len(params)==N` = tamaño exacto del struct C |
| P2 Result[T,E] | → **Manejo de fallo**: `(entrada, exito, mensaje)` + captura de stderr de darktable |
| P3 Backward compat | → Aplica igual: nuevos modos no rompen los existentes |
| P4 DI container | → `DIVERGENCIA JUSTIFICADA` (no hay contenedor; es un script) |
| P5 Interfaces delegan | → `DIVERGENCIA JUSTIFICADA` (sin capa de interfaces) |
| P6 Tests | → **Verificación**: `darktable-cli -d params` + render visual (no pytest) |
| P7 Code smells | → Aplica igual (revisión de duplicación, claridad) |
| P8 Patterns | → `DIVERGENCIA JUSTIFICADA` (script, no arquitectura de patrones) |

## Historial

| # | Fecha | Auditoría | Veredicto |
|---|-------|-----------|-----------|
| 01 | 2026-07-19 | XMP base: diagnóstico del pipeline roto | APROBADO (tras reconstrucción) |
| 02 | 2026-07-19 | Motor mejorado: regresión de color en escenas cálidas | APROBADO (tras corrección) |
| 03 | 2026-07-19 | Refactor: code smells y patrones (skills refactoring + design-patterns) | APROBADO |
| 04 | 2026-07-19 | Gate F1: núcleo como paquete (Planning 02, Fase A) — protocolo completo, no adaptado | APROBADO |

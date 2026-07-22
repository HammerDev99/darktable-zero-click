# docs/validate/ — Auditorías (fase Check/Act de CDAID)

Un archivo Markdown por auditoría. Sin fragmentación. Cada `AUDIT_*.md` contiene
la auditoría completa y sus correcciones (trazabilidad total).

## Convenciones

**Naming**: `AUDIT_{NN}_{YYYY-MM-DD}_{SLUG}.md`

## Adaptación del protocolo de 8 puntos a este proyecto

**Vigencia**: esta adaptación aplica a `AUDIT_01`–`03`, cuando el proyecto era
un **script de automatización headless** sin capas. Desde el Sprint 02
(paquete `zeroclick/`, `Result[T,E]` propio, DTOs congelados, pytest/ruff/mypy
reales), el código nuevo sí tiene arquitectura en capas — `AUDIT_04` en
adelante aplica el protocolo en su **forma estándar**, no esta tabla. Se deja
esta sección como referencia histórica de por qué P4/P5/P8 se justificaron
como divergencia en los primeros tres ciclos.

El protocolo SDD de 8 puntos (P1–P8) asume una app con arquitectura en capas
(DTOs, Result[T,E], DI container, patrones GoF). Hasta `AUDIT_03`, el
proyecto era un script de automatización headless, así que varios puntos se
clasificaban como `DIVERGENCIA JUSTIFICADA` por diseño, y el foco de
auditoría se reubicaba en lo que sí era crítico: **corrección del contrato
binario** (el struct del XMP coincide con lo que darktable espera) y
**corrección del resultado visual**.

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
| 05 | 2026-07-19 | Gate F2: motor de previsualización (Sprint 03) | APROBADO |
| 06 | 2026-07-19 | Gate F3: UI macOS (Sprint 04) | APROBADO |
| 07 | 2026-07-19 | Gate F4: distribución macOS, empaquetado + firma (Sprint 05) | APROBADO |
| 08 | 2026-07-20 | Gate F5: higiene de gates (ruff, build/dist trackeados) + Procesar Lote real (Sprint 06) | APROBADO |
| 09 | 2026-07-20 | Gate F6: migración a `src/` MVC + comparación lado a lado (cierre Sprint 06) | APROBADO |
| 10 | 2026-07-20 | Gate G1: logs y exportación parcial (Sprint 08, SPECs G-01/G-05/G-06) | APROBADO — **superada por AUDIT_11** |
| 11 | 2026-07-20 | Gate G2: re-auditoría del mismo alcance — 3 DEFECTOS que G1 no detectó, corregidos con TDD | APROBADO (87.5%) |
| 12 | 2026-07-20 | Gate G3: cierre de Fase G (Sprint 08, SPECs G-02/G-03/G-04) — 1 DEFECTO (limpieza de temporales en `_ejecutar_grupo`), corregido con TDD | APROBADO (87.5%) — **cierra la Fase G** |
| 13 | 2026-07-21 | Gate H: cierre de Fase H (Sprint 09, SPECs H-01 a H-06) — 2 DEFECTOS (condición de carrera en `_error_inesperado`, fuga de `QSettings` entre tests), corregidos con TDD | APROBADO (87.5%) — **cierra la Fase H** |
| 14 | 2026-07-22 | Gate I: cierre de Fase I (Sprint 10, SPECs I-01/I-02/I-03/I-05) — 2 DEFECTOS (crash de `QSplitter.restoreState()` ante tipo inválido, fuga real de `QSettings` a preferencias de macOS confirmada y limpiada), corregidos con TDD | APROBADO (87.5%) — **cierra la Fase I** |

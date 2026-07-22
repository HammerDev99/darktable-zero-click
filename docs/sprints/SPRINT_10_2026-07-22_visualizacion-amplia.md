# Sprint 10 — Visualización amplia del visor y ordenamiento del backlog

**Fecha inicio**: 2026-07-22
**Fecha cierre**: —
**Estado**: EN CURSO
**Objetivo**: Que las imágenes del visor ocupen la mayor parte de la pantalla
disponible (resolver DIF-05-02 de raíz), reparto de ancho ajustable, superficie
del visor encapsulada de cara a la Fase J, y 2 cierres baratos de AUDIT_13.
**Planning**: `docs/plannings/PLANNING_06_2026-07-22_visualizacion-amplia.md` — Fase I
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 10 (Fase I): `[████████......]` 20% (1/5 SPECs, I-04 condicional)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| I-01 — Imagen amplia (stretch) | 1 | 1 |
| I-02 — Splitter ajustable | 1 | 0 |
| I-03 — Superficie encapsulada | 1 | 0 |
| I-04 — Chrome compacto (opcional) | 1 | 0 |
| I-05 — Cierres baratos (DIF-05-03/04) | 1 | 0 |

Orden de ejecución: I-01 → verificación visual → decidir I-04 → I-02 → I-03 → I-05
(ver Planning 06, §"Orden de ejecución recomendado").

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 133 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-22 | SPEC-S10-I01 | `_panel()` y `VisorComparativo.__init__` en `visor.py`: `setStretch(1)` en `lbl_imagen` dentro de cada columna y en `layout_paneles` dentro del visor — causa raíz medida de DIF-05-02 (spike: 41%→80% del alto de ventana llega a la imagen) — commits `1bfefe9` (RED), `9b9335c` (GREEN). **Verificado visualmente en la Mac de 13" real** por el usuario: "mejoró muchísimo" | +1 |

## Auditorías

_(pendiente — se audita al cerrar la fase)_

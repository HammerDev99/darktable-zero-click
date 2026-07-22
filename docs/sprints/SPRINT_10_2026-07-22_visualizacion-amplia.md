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

Sprint 10 (Fase I): `[██████████████████████████████.]` 75% (3/4 SPECs activos — I-04 saltado, no cuenta)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| I-01 — Imagen amplia (stretch) | 1 | 1 |
| I-02 — Splitter ajustable | 1 | 1 |
| I-03 — Superficie encapsulada | 1 | 1 |
| I-04 — Chrome compacto (opcional) | — | **SALTADO** (decisión del usuario, 2026-07-22: I-01 ya se ve bien) |
| I-05 — Cierres baratos (DIF-05-03/04) | 1 | 0 |

Orden de ejecución: I-01 → verificación visual → decidir I-04 (**saltado**) → I-02 → I-03 → I-05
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
| 2026-07-22 | SPEC-S10-I04 (decisión, sin código) | **Saltado**: tras ver I-01 en la Mac de 13" real, el usuario decidió que no hace falta comprimir más el chrome (títulos/márgenes/spacing) — I-04 era explícitamente condicional a esa verificación (Planning 06, D4). Sin commit — decisión de alcance | 0 |
| 2026-07-22 | SPEC-S10-I02 | `QSplitter` reemplaza el `QHBoxLayout` central (proporción 1:3 vía `setStretchFactor`); `_restaurar_estado_splitter()`/`_guardar_estado_splitter()` persisten la posición en `QSettings`, validando al restaurar (mismo patrón de DIF-04-08: estado corrupto o que colapsa el panel de controles se ignora) — commits `49979af` (RED), `20c92da` (GREEN, incluye fix de una fuga de `QSettings` entre 2 tests del mismo archivo, mismo patrón que AUDIT_13). **Verificado visualmente en la Mac de 13" real** (captura enviada al usuario, app dejada abierta para que probara arrastrar el divisor) | +5 |

| 2026-07-22 | SPEC-S10-I03 | `tests/test_arquitectura.py` (nuevo): guarda estructural que escanea `src/` y confirma que ningún módulo fuera de `visor.py` toca `lbl_original`/`lbl_imagen` (ya se cumplía, sin cambio de comportamiento). Docstring de `VisorComparativo` documenta el contrato público estable (`cargar_preview`) que la futura Fase J debe respetar — commit `a2129ca` | +1 |

## Auditorías

_(pendiente — se audita al cerrar la fase)_

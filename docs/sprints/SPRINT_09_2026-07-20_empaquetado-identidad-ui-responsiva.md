# Sprint 09 — Empaquetado, identidad de la app y UI responsiva

**Fecha inicio**: 2026-07-20
**Fecha cierre**: —
**Estado**: EN CURSO
**Objetivo**: Nombre propio visible ("Darktable Zero Click"), icono simple,
ventana que nunca se sale de la pantalla, previews que escalan proporcionalmente,
y robustez de E/S del backlog diferido en AUDIT_11/AUDIT_12.
**Planning**: `docs/plannings/PLANNING_05_2026-07-20_empaquetado-identidad-ui-responsiva.md` — Fase H
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 09 (Fase H): `[███████.......]` 17% (1/6 SPECs)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| H-01 — Identidad (nombre) | 1 | 1 |
| H-04 — Previews responsivos | 1 | 0 |
| H-03 — Ventana acotada a pantalla | 1 | 0 |
| H-02 — Icono | 1 | 0 |
| H-05 — Robustez de E/S | 1 | 0 |
| H-06 — Cierres baratos (opcional) | 1 | 0 |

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

## Auditorías

_(pendiente — se audita al cerrar la fase)_

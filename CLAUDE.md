# CLAUDE.md — darktable-zero-click

Contexto operativo para agentes IA (nivel 1 de divulgación progresiva, framework
CDAID v2). Suficiente para el 80% de las tareas; para el detalle, ver la tabla de
navegación al final.

## Qué es

Pipeline **Zero-Click**: revela lotes de fotos de aventura/agua con `darktable-cli`
en segundo plano (sin abrir la GUI), con salida lista para Instagram/TikTok, por
CLI o desde una app de escritorio (PySide6) con previsualización en vivo.
Paquete Python instalable (estructura `src/` MVC — `model`/`view`/`controller`/`utils`;
`model/` sin dependencias fuera de stdlib, `view/` requiere PySide6 en runtime),
un solo autor.

## 8 Reglas Críticas del Proyecto

1. **XMP verificados**: los parámetros binarios de cada módulo se empaquetan con
   `struct.pack` según el struct C **real** de darktable 5.6 (release-5.6.0), y
   cada constructor termina en `assert len(p) == N`. Nunca inventar bytes: si el
   tamaño no calza, darktable descarta el módulo en silencio.
2. **`auto_presets_applied="0"`** en todo XMP: deja que darktable complemente con
   su stack scene-referred automático (exposición, calibración de color por EXIF).
3. **Aislamiento por proceso**: cada `darktable-cli` corre con `--configdir <tmp>`
   único + `--library :memory:`. Sin esto, procesos concurrentes chocan al
   bloquear la BD SQLite (`database is locked`).
4. **OpenCL desactivado** (`--conf opencl=FALSE`): en macOS con concurrencia
   produce fallos `cl2Metal`. Se compensa con paralelismo a nivel de proceso.
5. **Escenas cálidas** (`profundo`, `dorado`): el tinte cálido va en
   `midtones`/`highlights`, **nunca** `global_` — `velvia` y `haze` corren después
   del color balance en el pipeline y amplifican tintes globales hasta reventar
   cielos planos en naranja. Ver [AUDIT_02](docs/validate/AUDIT_02_2026-07-19_MOTOR-MEJORADO.md).
6. **Commits en español**, formato convencional, **sin firma de IA**.
7. **Value Objects sobre dicts sueltos**: escenas (`Escena`), tamaños de export
   (`Tamano`) y looks (`Look`) son `@dataclass(frozen=True)` con campos tipados
   — un typo falla en el momento (`TypeError`), no en silencio. Excepción
   consciente: los constructores de params binarios (`colorbalancergb_v5`, etc.)
   mantienen su lista larga de parámetros porque mapean 1:1 el struct C real;
   forzarlos a un objeto propio rompería la trazabilidad con la fuente de
   verdad. Ver [AUDIT_03](docs/validate/AUDIT_03_2026-07-19_REFACTOR_SMELLS.md).
8. **`Result[T,E]` para fallos esperados, no excepciones**: `Success`/`Failure`
   propios (`src/utils/resultado.py`, sin dependencia externa). Se usa donde
   un fallo es un resultado de negocio normal (p. ej. "darktable no está
   instalado" en `detectar_darktable()`), nunca como reemplazo genérico de
   `try/except`. La ruta resuelta se pasa siempre explícita por parámetro —
   sin variables globales — para que sea inyectable en tests. Ver
   [AUDIT_04](docs/validate/AUDIT_04_2026-07-19_GATE_F1_NUCLEO-PAQUETE.md).

## Estado Actual

| Métrica | Valor |
|---|---|
| Escenas curadas (`src/model/presets.py`) | 8 |
| Películas disponibles (`src/assets/luts/`) | 294 (RawTherapee CC0) + 1 propia |
| Módulos darktable integrados | 8 (denoise, haze, toneequal, diffuse, velvia, colorbalancergb, sigmoid, lut3d) |
| Estructura | `src/{model,view,controller,utils,assets}` (instalable, `pip install -e .` vía `package-dir`, sin shims en la raíz — CLI se corre con `python3 -m model.X`) + `config/` para empaquetado + `data/` para fotos personales |
| Tests automatizados | 143 (pytest, portables — sin depender de `src/assets/luts/HaldCLUT/` ni fotos reales; `tests/conftest.py` aísla `QSettings` para no tocar preferencias reales del usuario — **el import de `QSettings` en cada test debe ser local a la función, nunca a nivel de módulo**, o el aislamiento no aplica: AUDIT_14 encontró y corrigió una fuga real a `~/Library/Preferences/`) |
| Quality gates | `pytest -x` + `ruff check .` + `mypy` — todos limpios |
| Verificación | Gates automatizados + `darktable-cli -d params` + revisión visual (obligatoria en Mac de 13" real para SPECs de UI/ventana) + hash SHA-256 de regresión |
| Repo | `github.com/HammerDev99/darktable-zero-click` (privado) |
| Roadmap activo | [Sprint 10](docs/sprints/SPRINT_10_2026-07-22_visualizacion-amplia.md) (Fase I: imagen amplia en el visor, splitter ajustable, superficie del visor encapsulada de cara a una futura Fase J con zoom/pan, cierres baratos) **COMPLETADO** — 4/4 SPECs activos auditados en [AUDIT_14](docs/validate/AUDIT_14_2026-07-22_GATE_I_CIERRE_FASE_I.md), ejecutando [Planning 06](docs/plannings/PLANNING_06_2026-07-22_visualizacion-amplia.md). Backlog abierto: DIF-05-01 (visor con zoom/pan, Fase J) y DIF-04-04/05 (refactor MVC/CLI, Fase K). Sprint 09 (Fase H) COMPLETADO — ver [AUDIT_13](docs/validate/AUDIT_13_2026-07-21_GATE_H_CIERRE_FASE_H.md). (Fase E de Windows de Planning 02 sigue diferida) |

## Navegación (niveles 2 y 3)

| Necesito... | Ir a |
|---|---|
| Arquitectura interna profunda (cómo se construye un XMP, concurrencia) | [README.md](README.md) — nivel 2 |
| Decisiones arquitectónicas y su justificación | [docs/plannings/](docs/plannings/) — Plan |
| Qué se implementó y sus SPECs | [docs/sprints/](docs/sprints/) — Do |
| Auditorías y correcciones aplicadas | [docs/validate/](docs/validate/) — Check/Act |

## Compact Instructions

Al compactar, preservar: las 8 reglas críticas, el estado actual, y la ubicación
de la evidencia (docs/validate/). El detalle de implementación vive en README.md
y es recuperable; las reglas críticas y las lecciones de auditoría no deben
perderse.

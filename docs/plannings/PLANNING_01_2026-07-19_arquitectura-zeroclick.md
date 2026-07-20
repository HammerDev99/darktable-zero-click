# Planning 01 — Arquitectura del pipeline Zero-Click

**Fecha**: 2026-07-19
**Origen**: Bug report (el XMP maestro inicial no producía cambios visibles) + feature request (automatización de revelado por lotes)
**Objetivo**: Revelar lotes de fotos de aventura/agua sin abrir Darktable, con salida lista para redes, con parámetros verificables y reproducibles.
**Metodología**: SDD / Fix-driven

## Estado Previo / Contexto

El proyecto arrancó con un `orquestador.py` funcional a medias y un `master_auto.xml`
construido a mano (fuera de este proyecto) cuyos parámetros binarios estaban
corruptos o fuera de rango. Síntoma: la foto "procesada" salía idéntica a un
revelado por defecto — darktable descartaba los módulos en silencio.

| Métrica | Valor inicial | Target |
|---|:---:|:---:|
| Módulos que darktable acepta del XMP | 1 de 4 (resto descartado) | 100% aceptados |
| Fotos procesadas correctamente en lote | 1 de 6 | 6 de 6 |
| Reproducibilidad de los parámetros | Ninguna (bytes a mano) | Generados desde struct C verificado |

## Decisiones Arquitectónicas

| # | Decisión | Razón | Alternativa descartada |
|---|----------|-------|------------------------|
| D1 | Motor: `darktable-cli` (no la GUI, no otra librería) | Mismo motor de revelado que la app, headless, apto para lotes en segundo plano | GUI (rompe Zero-Click); ImageMagick/PIL (sin revelado RAW scene-referred) |
| D2 | Parámetros XMP generados en Python desde el struct C real de darktable 5.6 | Única forma de garantizar que darktable no descarte el módulo; reproducible y auditable | Editar XMP a mano (frágil, no verificable — causó el bug inicial) |
| D3 | Aislamiento por proceso: `--configdir` temporal + `--library :memory:` | Procesos concurrentes chocan al bloquear la BD SQLite compartida | BD compartida (colisiones `database is locked`); procesar en serie (lento) |
| D4 | Concurrencia con `ThreadPoolExecutor` (3 workers) + reparto de hilos OpenMP | El costo real es el subproceso `darktable-cli`; los hilos coordinan el fan-out | `ProcessPoolExecutor` (innecesario, el trabajo pesado ya es subproceso externo) |
| D5 | OpenCL desactivado en macOS | Fallos `cl2Metal` con concurrencia | Dejar OpenCL (cuelgues intermitentes) |
| D6 | Dos sistemas de look: escenas curadas (`presets.py`) y películas LUT (`peliculas.py`) | Cubren dos necesidades distintas: gradación propia auto-inteligente vs. emulación analógica pura | Un solo sistema (limita expresividad) |

## Alcance (fases del roadmap)

### Fase A — Base técnica verificada
| ID | Objetivo | Archivo(s) | Esfuerzo |
|----|----------|-----------|:--------:|
| A-01 | Reconstruir params binarios contra fuente C 5.6 | `presets.py` | Alto |
| A-02 | Orquestador con aislamiento + concurrencia | `orquestador.py` | Medio |

### Fase B — Biblioteca de escenas para redes
| ID | Objetivo | Archivo(s) | Esfuerzo |
|----|----------|-----------|:--------:|
| B-01 | 8 escenas curadas agua/aventura | `presets.py` | Medio |
| B-02 | Export nativo 1080×1920 (9:16) para IG/TikTok | `orquestador.py` | Bajo |

### Fase C — Motor mejorado (Camino A)
| ID | Objetivo | Archivo(s) | Esfuerzo |
|----|----------|-----------|:--------:|
| C-01 | tone equalizer + haze removal + velvia en las 8 escenas | `presets.py` | Alto |

### Fase D — Emulación de película (Camino B)
| ID | Objetivo | Archivo(s) | Esfuerzo |
|----|----------|-----------|:--------:|
| D-01 | Sistema `lut3d` + colección RawTherapee CC0 | `peliculas.py`, `orquestador.py` | Alto |
| D-02 | Generador de LUTs propios | `luts_personalizados.py` | Bajo |

## Hallazgos Diferidos

| ID | Hallazgo | Razón |
|----|----------|-------|
| DIF-01 | App de escritorio (GUI + previsualización en vivo) | Fuera del alcance actual; el README §8 deja preparada la API importable. **→ Atendido en [Planning 02](PLANNING_02_2026-07-19_app-escritorio.md)** |
| DIF-02 | Suite de tests automatizada (pytest) | Bajo ROI para un script de un autor; validación por `assert` + render visual cubre el riesgo real |

## Criterios de Éxito

- [x] darktable acepta el 100% de los módulos del XMP (`version ok / params ok`)
- [x] Las 6 fotos del lote se procesan sin error
- [x] Los parámetros son reproducibles (regenerables con `python3 presets.py`)
- [x] Salida lista para redes sin recompresión de la plataforma

# Sprint 03 — Fase B: Motor de previsualización

**Fecha inicio**: 2026-07-19
**Objetivo**: Implementar el motor de previsualización (previews a baja resolución, caché en disco con invalidación, y cola de trabajos con cancelación) que soportará la futura GUI de la app de escritorio.
**Planning**: `docs/plannings/PLANNING_02_2026-07-19_app-escritorio.md` — Fase B
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 03 (Fase B): `[████████████████████████████████████████]` 100% (3/3 SPECs)

| Fase | Total | Completados |
|------|:-----:|:-----------:|
| B — Motor previews | 3 | 3 |

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 35 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-19 | SPEC-S03-B1 | Servicio previews a baja resolución (motor_previews) | +2 |
| 2026-07-19 | SPEC-S03-B2 | Caché en disco con invalidación vía MD5 | +3 |
| 2026-07-19 | SPEC-S03-B3 | ColaPreviews concurrente con cancelación | +2 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Post-Sprint | Delta |
|---------|:----------:|:-----------:|:-----:|
| Tests | 35 | 42 | +7 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

---

## SPEC-S03-B1: Servicio de previews a baja resolución

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase B |
| **Archivos** | `zeroclick/motor_previews.py`, `tests/test_motor_previews.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Crear `zeroclick/motor_previews.py`.
2. Definir una función `generar_preview(entrada: Path, look: Look, darktable_cli: Path, dir_cache: Path) -> Result[Path, str]`
3. Debe reusar `orquestador.procesar_imagen` con bounds de ~720 px (e.g. `Tamano(ancho=720, alto=720, calidad=80)`).
4. El archivo de salida debe guardarse en `dir_cache`.

**Criterios de aceptación**:
- [x] Llama a `procesar_imagen` con los parámetros adecuados (720px, calidad 80).
- [x] Devuelve Success(ruta_preview) o Failure(mensaje).
- [x] `pytest -x` sin errores en la nueva función.

---

## SPEC-S03-B2: Caché en disco con invalidación

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase B |
| **Archivos** | `zeroclick/motor_previews.py`, `tests/test_motor_previews.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Implementar `obtener_preview_cacheado(entrada: Path, look: Look, dir_cache: Path) -> Path | None`.
2. Calcular una clave (hash MD5 o SHA-1) usando el path absoluto de la foto, su timestamp de modificación (mtime) y el id/slug del look.
3. Esto invalida automáticamente el caché si la foto fuente cambia (cambia el mtime) o si cambia el look.
4. (Opcional por ahora: LRU límite de tamaño).

**Criterios de aceptación**:
- [x] El hash cambia si cambia el archivo o el mtime o el look.
- [x] Devuelve el Path si el preview ya existe, o None si no.

---

## SPEC-S03-B3: Cola de trabajos cancelable con prioridad

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase B |
| **Archivos** | `zeroclick/motor_previews.py`, `tests/test_motor_previews.py` |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Crear clase `ColaPreviews` que orqueste la generación de previews usando hilos (`concurrent.futures.ThreadPoolExecutor`).
2. Permitir pedir un preview (prioridad alta).
3. Permitir cancelar trabajos pendientes si la interfaz gráfica cambia de foto.

**Criterios de aceptación**:
- [x] Se pueden encolar trabajos.
- [x] Se puede cancelar la cola (los trabajos pendientes que aún no iniciaron son descartados).
- [x] Callback o Future que retorna la ruta del preview cuando termina.


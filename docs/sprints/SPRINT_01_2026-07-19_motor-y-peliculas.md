# Sprint 01 — Motor Zero-Click y sistema de películas

**Fecha**: 2026-07-19
**Objetivo**: Llevar el pipeline de "no funciona" a dos bibliotecas de look completas (escenas + películas), con parámetros verificados.
**Planning**: `docs/plannings/PLANNING_01_2026-07-19_arquitectura-zeroclick.md`
**Metodología**: SDD / CDAID

## Estado General

Sprint 01: `[████████████████████████████████████████]` 100% (7/7 SPECs)

| Fase | Tema | Total | Completados |
|------|------|:-----:|:-----------:|
| A | Base técnica verificada | 2 | 2 |
| B | Biblioteca de escenas | 2 | 2 |
| C | Motor mejorado (Camino A) | 1 | 1 |
| D | Emulación de película (Camino B) | 2 | 2 |

## Nota de convención (divergencia justificada global)

Los templates SDD incluyen criterios `pytest -x` / `ruff` / `mypy` y patrones
`Result[T,E]` / `@dataclass(frozen=True)`. Este proyecto es un **script de
automatización de un solo autor**, no una app con arquitectura en capas: no usa
esos patrones ni tiene suite de tests. Se sustituyen por los criterios de
verificación **reales** que sí aplican al dominio:

- **`assert len(params) == N`** — valida el tamaño exacto del struct C (equivale a un test de contrato del DTO binario).
- **`darktable-cli -d params`** reporta `version ok / params ok` — el motor acepta el módulo (no lo descarta).
- **Revisión visual del render** — el resultado exportado cumple la intención del look.

Esto es `DIVERGENCIA JUSTIFICADA`, no `DEFECTO`: el mecanismo de verificación
existe y es efectivo, solo que adaptado al dominio (revelado fotográfico headless).

---

## Fase A — Base técnica verificada

### SPEC-S01-A1: Reconstruir parámetros binarios contra la fuente C de darktable 5.6

| Campo | Valor |
|-------|-------|
| **Origen** | Bug: el XMP inicial producía revelado idéntico al default (ver AUDIT_01) |
| **Archivos** | `presets.py` (constructores `sigmoid_v3`, `colorbalancergb_v5`, `diffuse_v2`, `denoiseprofile_v12_auto`) |
| **Prioridad** | P0 — sin esto, nada del pipeline produce efecto |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Descargar `release-5.6.0` de cada módulo, localizar `dt_iop_<mod>_params_t`.
2. Empaquetar con `struct.pack` campo por campo, respetando orden, tipo y versión (`DT_MODULE_INTROSPECTION`).
3. `auto_presets_applied="0"` en el XMP raíz.

**Criterios de aceptación**:
- [x] `assert len(p) == N` pasa para cada módulo (struct exacto)
- [x] `darktable-cli -d params` reporta `version ok / params ok`
- [x] La imagen exportada difiere del revelado por defecto (efecto aplicado)

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

### SPEC-S01-A2: Orquestador con aislamiento de procesos concurrentes

| Campo | Valor |
|-------|-------|
| **Origen** | Requisito de rendimiento: procesar lotes en paralelo sin colisiones |
| **Archivos** | `orquestador.py:83-137` (`procesar_imagen`, `ejecutar_lote`) |
| **Prioridad** | P0 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. `--configdir` temporal único por proceso + `--library :memory:`, con limpieza en `finally`.
2. `ThreadPoolExecutor(3)` + `OMP_NUM_THREADS` repartido.
3. `--conf opencl=FALSE`.

**Criterios de aceptación**:
- [x] 3 procesos en paralelo sin error `database is locked`
- [x] Sin cuelgues `cl2Metal` en macOS
- [x] Directorios temporales eliminados tras cada proceso

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

---

## Fase B — Biblioteca de escenas para redes

### SPEC-S01-B1: 8 escenas curadas para agua/aventura

| Campo | Valor |
|-------|-------|
| **Origen** | Feature request: looks para contenido de buceo/adrenalina en IG/TikTok |
| **Archivos** | `presets.py` (`PRESETS`) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Definir 8 escenas (natural, oceano, profundo, tormenta, adrenalina, dorado, tropical, bn) como datos declarativos.
2. Ensamblado RAW (con denoise+sigmoid) y JPG (sin ellos) por escena.

**Criterios de aceptación**:
- [x] Las 8 escenas generan XMP válidos (raw+jpg)
- [x] Cada una produce un render visualmente distinto y coherente con su intención

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

### SPEC-S01-B2: Export nativo 1080×1920 para redes

| Campo | Valor |
|-------|-------|
| **Origen** | Investigación: Instagram recomprime >1080px o >1.5MB |
| **Archivos** | `orquestador.py` (`SOCIAL`, `COMPLETO`, flag `--completo`) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Criterios de aceptación**:
- [x] Salida por defecto exacta a 1080×1920, calidad 88, <1.5MB
- [x] `--completo` exporta a resolución original

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

---

## Fase C — Motor mejorado (Camino A)

### SPEC-S01-C1: Integrar tone equalizer, haze removal y velvia

| Campo | Valor |
|-------|-------|
| **Origen** | Investigación de módulos de mayor impacto para agua/acción |
| **Archivos** | `presets.py` (`toneequal_v2`, `hazeremoval_v3`, `velvia_v2`) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. Constructores de los 3 structs (toneequal 72B, hazeremoval 16B, velvia 8B).
2. Sumarlos a las 8 escenas con parámetros por escena.

**Criterios de aceptación**:
- [x] `assert` de tamaño pasa para los 3 módulos
- [x] `darktable-cli` los reporta `enabled` en el pipeline
- [x] Render mejora cielos reventados + sombras negras (verificado en `tormenta`)
- [x] **Sin regresión de color** en escenas cálidas → generó AUDIT_02 (ver Act)

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

---

## Fase D — Emulación de película (Camino B)

### SPEC-S01-D1: Sistema lut3d + colección RawTherapee

| Campo | Valor |
|-------|-------|
| **Origen** | Investigación: packs de emulación de película como looks seleccionables |
| **Archivos** | `peliculas.py`, `orquestador.py` (modos `--pelicula`, `--peliculas`, `--previews-peliculas`) |
| **Prioridad** | P1 |
| **Estado** | `[x]` completado |

**Cambios requeridos**:
1. `lut3d_v3` (struct 12940B, ruta relativa a `def_path`).
2. `listar_peliculas` + `resolver_pelicula` (búsqueda difusa).
3. Descargar colección RawTherapee (CC0, 294 LUTs) a `luts/`.

**Criterios de aceptación**:
- [x] `darktable-cli` carga `lut3d` (`successfully loaded module lut3d`)
- [x] 10 películas curadas producen looks auténticos y distintos
- [x] Búsqueda por palabras resuelve nombres parciales

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

### SPEC-S01-D2: Generador de LUTs propios + ZeroClick Teal Orange

| Campo | Valor |
|-------|-------|
| **Origen** | Formalizar el LUT teal-orange usado para validar `lut3d` |
| **Archivos** | `luts_personalizados.py`, `luts/Custom/ZeroClick Teal Orange.cube` |
| **Prioridad** | P2 |
| **Estado** | `[x]` completado |

**Criterios de aceptación**:
- [x] Genera `.cube` válido (curva smoothstep + split-tone por luminancia Rec.709)
- [x] Aparece en el catálogo y se resuelve con `--pelicula "zeroclick"`
- [x] Reproducible byte a byte con `python3 luts_personalizados.py`

**Verificado**: 2026-07-19 | **Commit**: `0c2f447`

---

## Decisiones Tomadas

| # | Decisión | Razón | Alt. descartada |
|---|----------|-------|-----------------|
| 1 | Tone mapper: sigmoid (no filmic/AgX) | Menos ajuste manual, mejor para lotes | Filmic (requiere calibración por foto) |
| 2 | Escenas cálidas con tinte en midtones, no global | velvia/haze amplifican tintes globales (ver AUDIT_02) | Tinte global (revienta cielos en naranja) |
| 3 | Películas sin colorbalance/velvia propios | El color debe venir puro del stock analógico | Mezclar gradación propia (contamina la emulación) |
| 4 | Colección completa (402MB) sobre selección | Máxima variedad; `.gitignore` la excluye del repo | Solo 10 LUTs (menos opciones futuras) |

## Trazas de Delegación

| Decisión | Propuesta IA | Aprobación Humano |
|----------|-------------|-------------------|
| Tone mapper sigmoid | Recomendado | ✅ Aprobado |
| Boost "ligero" en escenas | Opción recomendada | ✅ Aprobado |
| Reorientar a IG/TikTok agua/aventura | — | ✅ Solicitado por el usuario |
| Camino A antes que B | Recomendado | ✅ Aprobado |
| Descargar colección completa vs. curada | Sugería selección de 10 | ⚠️ Usuario eligió zip completo |
| Fijar LUT teal-orange (Forma 1 vs 2) | Recomendó Forma 1 | ✅ Aprobado |

# Auditoría #04 — Gate F1: Núcleo como paquete (Fase A, Planning 02)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-19 |
| **Fase evaluada** | A: Núcleo paquete (SPEC-S02-A1, A2, A3, `docs/sprints/SPRINT_02`) |
| **Agentes** | 1 (continuación dirigida, sin sub-agentes paralelos) |
| **Skills** | — (protocolo CDAID aplicado directamente) |
| **Baseline** | 0 tests, ruff N/A, mypy N/A (sin estructura de paquete) |
| **Post-corrección** | 35 tests, ruff limpio, mypy limpio |
| **Tasa SDD** | 100% (8/8) |
| **Veredicto** | **APROBADO** |

## Nota metodológica: protocolo completo, no adaptado

A diferencia de `AUDIT_01`–`03` (donde el protocolo de 8 puntos se adaptaba
porque el código era un script sin capas), esta fase **sí** introduce las
convenciones completas que Planning 02 exige para código nuevo: DTOs
congelados, `Result[T,E]`, y quality gates ejecutables (pytest/ruff/mypy). El
protocolo se aplica aquí en su forma estándar.

## 1. Checklist de Gate

### Funcional
- [x] `import zeroclick` funciona con el paquete instalado en modo editable
- [x] Los 6 modos de CLI funcionan idéntico a través de los shims de compatibilidad
- [x] Lote real contra `darktable-cli` (6 fotos) sin error
- [x] `detectar_darktable()` resuelve la instalación real en macOS

### Seguridad
- [x] Sin credenciales ni rutas de usuario hardcodeadas en el código nuevo
- [x] `.venv/` excluido de git (no se versiona el entorno)

### Calidad
- [x] `ruff check .` limpio
- [x] `mypy` limpio (7 archivos fuente)
- [x] `pytest -x` → 35/35

### Arquitectura
- [x] Separación núcleo (`zeroclick/`) / CLI (shims en raíz) — la futura app de escritorio consumirá el mismo núcleo sin duplicar lógica (D4, Planning 02)
- [x] Abstracción de plataforma existe y es inyectable en tests (sin acoplar a `platform.system()` real)

## 2. Conformidad SDD (Protocolo 8 Puntos, forma estándar)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | `Escena`, `Tamano`, `Look` — `@dataclass(frozen=True)`; `Success`/`Failure` — `@dataclass(frozen=True)` genéricos |
| P2 | CONFORME | `detectar_darktable() -> Result[Path, str]`; camino de fallo explícito en la firma, sin excepciones para un caso de negocio esperado |
| P3 | CONFORME | CLI backward-compatible verificado (shims + ejecución real con darktable) |
| P4 | DIVERGENCIA JUSTIFICADA | No hay contenedor DI — el proyecto no tiene servicios con ciclo de vida que lo requieran; `detectar_darktable` se resuelve una vez en `main()` y se pasa por parámetro explícito (inyección manual, suficiente para el tamaño actual) |
| P5 | CONFORME | `Look.xmp_para()` delega correctamente según extensión de archivo (probado) |
| P6 | CONFORME | 35 tests, cubren Success y Failure paths de `detectar_darktable`, casos exacto/ambiguo/neutro de `resolver_pelicula`, parsing válido/inválido/truncado de `dimensiones_jpg` |
| P7 | CONFORME | Sin smells nuevos detectados (ver además `AUDIT_03`, previo a esta fase) |
| P8 | CONFORME | Value Object (frozen dataclass) + Factory Method (`look_escena`/`look_pelicula`) — mismos patrones ya establecidos en `AUDIT_03`, aplicados consistentemente al código nuevo |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 7 |
| DIVERGENCIA JUSTIFICADA | 1 |
| DEFECTO | 0 |

**Tasa de paso**: (7 + 1) / 8 = **100%** (meta ≥85%) ✅

## 3. Reporte

Sin hallazgos de severidad. La fase se implementó siguiendo el ciclo
Ready→RED→GREEN→Gate→Done por cada uno de los 3 SPECs, con verificación
activa en cada paso (no solo al final):

- **A1**: verificado con hash SHA-256 del conjunto de XMP (idéntico antes/después) + ejecución real del CLI vía darktable-cli.
- **A2**: verificado con las 3 ramas de plataforma (macOS real, Windows simulado, Linux simulado) + CLI real sin regresión.
- **A3**: verificado con la suite completa (35 tests) + gates de lint/tipos.

## 4. Correcciones Aplicadas

Ninguna — no se detectaron defectos durante esta fase (a diferencia de
`AUDIT_01` y `AUDIT_02`, que sí encontraron y corrigieron problemas reales).

## 5. Hallazgos Diferidos

| ID | Hallazgo | Sprint estimado |
|----|----------|:---------------:|
| DIF-04-01 | `BASE_DIR` sigue asumiendo que los datos (`fotos_raw/`, `luts/`, `presets/`) viven junto al código fuente — válido para el CLI de desarrollo, pero una app empaquetada (Fase D) necesitará un directorio de datos de usuario del SO (p. ej. `~/Library/Application Support/`) | Fase D |
| DIF-04-02 | Fase E (Windows) tiene la ruta de detección diseñada (`RUTAS_CONOCIDAS["Windows"]`) pero **no verificada en máquina real** — queda como estaba previsto en Planning 02 (D5) | Fase E |

## 6. Veredicto

**APROBADO**. Fase A de Planning 02 completa: los 3 SPECs cumplen sus
criterios de aceptación, el gate de calidad está limpio, y no hay
regresión sobre el CLI existente. Queda lista para Fase B (motor de
previsualización) cuando se retome el desarrollo.

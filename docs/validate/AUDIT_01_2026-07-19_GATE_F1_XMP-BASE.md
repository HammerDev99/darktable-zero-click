# Auditoría #01 — Gate F1: XMP base y pipeline

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-19 |
| **Fase evaluada** | A: Base técnica (SPEC-S01-A1, A2) |
| **Auditor** | Diagnóstico dirigido (decodificación de params + ejecución de darktable-cli) |
| **Skills** | — |
| **Baseline** | 1/4 módulos aceptados, 1/6 fotos procesadas |
| **Post-corrección** | 4/4 módulos aceptados, 6/6 fotos procesadas |
| **Tasa SDD (adaptada)** | 100% (tras corrección) |
| **Veredicto** | APROBADO (tras reconstrucción) |

## 1. Checklist de Gate

### Funcional
- [x] darktable exporta sin error
- [x] La imagen exportada refleja los módulos del XMP (no es el revelado default)

### Contrato binario (adaptación de P1)
- [x] Cada `params` decodifica al tamaño exacto de su struct C 5.6
- [x] `modversion` coincide con `DT_MODULE_INTROSPECTION` de la fuente

### Calidad
- [x] Parámetros reproducibles desde código (no bytes a mano)

### Arquitectura
- [x] Aislamiento de proceso evita colisiones de BD

## 2. Conformidad SDD (protocolo adaptado)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 (contrato binario) | **DEFECTO → corregido** | Los blobs de `lens` y `denoiseprofile` eran base64 corrupto (indescomprimible); `exposure` tenía black=1.0 (fuera de rango); `sigmoid` declaraba contraste=100 (máx real 10) |
| P2 (manejo de fallo) | CONFORME | Captura de stderr nativo de darktable por proceso |
| P3 (backward compat) | N/A | Primer establecimiento |
| P4 (DI) | DIVERGENCIA JUSTIFICADA | Es un script |
| P5 (interfaces) | DIVERGENCIA JUSTIFICADA | Sin capa de interfaces |
| P6 (verificación) | **DEFECTO → corregido** | No había forma de detectar el descarte silencioso; se añadió `assert` de tamaño + `-d params` |
| P7 (code smells) | CONFORME | — |
| P8 (patterns) | DIVERGENCIA JUSTIFICADA | Script |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 2 |
| DIVERGENCIA JUSTIFICADA | 3 |
| DEFECTO (corregido) | 2 |
| N/A | 1 |

**Tasa de paso** (CONFORME + JUSTIFICADA) / (Total − N/A) = 5/7 = **71%** pre-corrección → **100%** post-corrección.

## 3. Reporte de diagnóstico

**Hallazgo raíz**: el `master_auto.xml` inicial (construido a mano fuera del
proyecto) contenía parámetros binarios corruptos/fuera de rango. darktable los
**descartaba en silencio** y aplicaba el revelado por defecto — por eso la única
foto "procesada" existente era byte-por-byte equivalente a un export sin XMP.

Causa secundaria: rutas del orquestador apuntaban a una carpeta inexistente
(`carpeta sin título 2`) y el preset se llamaba `.xml` en vez de `.xmp`.

## 4. Correcciones Aplicadas

| # | ID | Hallazgo | Fix | Verificación |
|---|-----|----------|-----|:-------------:|
| 1 | P1 | Params corruptos/fuera de rango | Reconstrucción con `struct.pack` desde struct C 5.6 | `assert len==N` |
| 2 | P6 | Descarte silencioso indetectable | `assert` de tamaño + `darktable-cli -d params` | `version ok/params ok` |
| 3 | — | Rutas rotas + extensión `.xml` | Rutas relativas correctas en `orquestador.py` | 6/6 procesadas |

## 5. Hallazgos Diferidos

| ID | Hallazgo | Sprint estimado |
|----|----------|:---------------:|
| — | (ninguno) | — |

## 6. Veredicto

**APROBADO** tras reconstrucción. El pipeline pasó de 1/6 a 6/6 fotos procesadas
correctamente, con el 100% de los módulos aceptados por darktable. Este defecto
motivó la Regla Crítica #1 (params verificados con `assert`) en CLAUDE.md.

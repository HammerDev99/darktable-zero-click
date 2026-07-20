# Auditoría #02 — Motor mejorado: regresión de color en escenas cálidas

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-19 |
| **Fase evaluada** | C: Motor mejorado (SPEC-S01-C1) |
| **Auditor** | Verificación visual de render + aislamiento experimental de módulos |
| **Skills** | — |
| **Baseline** | 8/8 escenas generan XMP válido; 6/8 con color correcto |
| **Post-corrección** | 8/8 con color correcto |
| **Tasa SDD (adaptada)** | 100% (tras corrección) |
| **Veredicto** | APROBADO (tras corrección) |

## 1. Checklist de Gate

### Funcional
- [x] Los 3 módulos nuevos (toneequal, hazeremoval, velvia) cargan `enabled`
- [x] Recuperan cielos reventados + sombras negras (verificado en `tormenta`)

### Corrección de resultado (adaptación de P6)
- [x] Ninguna escena produce un viraje de color no intencionado

### Calidad
- [x] Causa raíz documentada en código y en Regla Crítica #5

## 2. Conformidad SDD (protocolo adaptado)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 (contrato binario) | CONFORME | toneequal 72B, hazeremoval 16B, velvia 8B — `assert` pasa |
| P3 (backward compat) | CONFORME | 6 escenas sin cambios; solo se ajustaron 2 |
| P6 (verificación) | **DEFECTO → corregido** | `profundo` y `dorado` salían naranja sobre cielo plano |
| P7 (code smells) | CONFORME | — |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 3 |
| DIVERGENCIA JUSTIFICADA | 0 |
| DEFECTO (corregido) | 1 |

**Tasa de paso**: 3/4 = **75%** pre-corrección → **100%** post-corrección.

## 3. Reporte de diagnóstico

**Síntoma**: tras integrar el motor mejorado, `profundo` y `dorado` reventaban en
naranja/marciano sobre una toma de superficie con cielo gris grande.

**Método de aislamiento**: se exportaron 3 variantes de `profundo`, cada una
quitando un módulo (`sin_haze`, `sin_velvia`, `sin_te`). Las tres seguían naranjas
→ el defecto **no era de un solo módulo**, sino de la **interacción**.

**Causa raíz**: `velvia` y `hazeremoval` corren **después** de `colorbalancergb` en
el pipeline de darktable. Cualquier tinte cálido **global** que añade el color
balance sobre un cielo plano (baja saturación) es luego **amplificado** por velvia
(que actúa justo sobre lo poco saturado) y haze (que realza color en zonas de bajo
contraste). Resultado: naranja descontrolado.

## 4. Correcciones Aplicadas

| # | ID | Hallazgo | Fix | Verificación |
|---|-----|----------|-----|:-------------:|
| 1 | P6 | `profundo` naranja | Calidez movida de `global_` a `midtones`/`shadows`; velvia 30→6, haze 0.32→0.12 | Render limpio |
| 2 | P6 | `dorado` naranja | Ámbar solo en `highlights` + teal en `shadows`; sin `global_`; haze 0.15→0; velvia 20→6 | Render limpio |

**Regla derivada** (Regla Crítica #5 en CLAUDE.md): en escenas con velvia/haze, el
tinte cálido va en midtones/highlights, nunca global.

## 5. Hallazgos Diferidos

| ID | Hallazgo | Sprint estimado |
|----|----------|:---------------:|
| DIF-A | `profundo`/`dorado` son escenas "de autor": óptimas sobre su sujeto real (buceo azul / atardecer), aceptables sobre otros. No requiere fix, es una característica documentada. | — |

## 6. Veredicto

**APROBADO** tras corrección. Las 8 escenas producen color correcto. El defecto
fue de interacción entre módulos (orden del pipeline), no de contrato binario —
capturado por verificación visual, que es el instrumento de Check apropiado para
este dominio.

# Sprint 05 — Fase D: Distribución macOS

**Fecha inicio**: 2026-07-19
**Objetivo**: Empaquetar la aplicación como .app para macOS y prepararla para distribución.
**Planning**: `docs/plannings/PLANNING_02_2026-07-19_app-escritorio.md` — Fase D
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 05 (Fase D): `[████████████████████████████████████████]` 100% (2/2 SPECs)

| Fase | Total | Completados |
|------|:-----:|:-----------:|
| D — Distribución macOS | 2 | 2 |

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 52 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-19 | SPEC-S05-D1 | Script empaquetado y main.py | +1 |
| 2026-07-19 | SPEC-S05-D2 | Script para codesign ad-hoc | +1 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Post-Sprint | Delta |
|---------|:----------:|:-----------:|:-----:|
| Tests | 52 | 54 | +2 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

---

## SPEC-S05-D1: Empaquetado .app

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase D |
| **Archivos** | `build_app.py` / `pyproject.toml`, `zeroclick/ui/main.py` |
| **Prioridad** | P1 |
| **Estado** | `[ ]` pendiente |

**Cambios requeridos**:
1. Proveer un punto de entrada principal `zeroclick/ui/main.py` o similar que inicialice y muestre `ZeroClickApp` integrando los widgets (C1-C4).
2. Configurar `PyInstaller` (o `briefcase`) para compilar la aplicación, ignorando `tests/` y asegurando que se incluyan assets y presets si es necesario (el paquete base asume rutas relativas).
3. Asegurar que al arrancar, el empaquetado sea capaz de ejecutar validaciones de plataforma (encontrar darktable-cli).

**Criterios de aceptación**:
- [x] Punto de entrada `main.py` funcional que levanta la GUI con todos los paneles integrados.
- [x] Script de empaquetado produce un `ZeroClick.app` ejecutable (macOS).
- [x] El ejecutable embebido levanta sin errores de ModuleNotFound y encuentra `darktable-cli` según las reglas de Fase A.

---

## SPEC-S05-D2: Firma y notarización (Simulada/Opcional en CI local)

| Campo | Valor |
|-------|-------|
| **Origen** | Planning 02, Fase D |
| **Archivos** | `Makefile` o script de build |
| **Prioridad** | P2 |
| **Estado** | `[ ]` pendiente |

**Cambios requeridos**:
1. Como el firmado real requiere certificados Apple Developer de pago, este SPEC documentará/automatizará el comando de `codesign` y `xcrun altool` (o `notarytool`) en un `Makefile` o script.
2. Si no hay certificado presente, se firmará ad-hoc o saltará silenciosamente advirtiendo.

**Criterios de aceptación**:
- [x] Script de build que soporta un flag o variable de entorno para firmar la app.
- [x] `codesign` ad-hoc o válido se aplica al `.app` generado.

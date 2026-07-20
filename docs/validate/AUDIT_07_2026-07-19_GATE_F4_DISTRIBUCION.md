# Auditoría #07 — Gate F4: Distribución macOS (Fase D, Planning 02)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-19 |
| **Fase evaluada** | D: Distribución macOS (SPEC-S05-D1, D2, `docs/sprints/SPRINT_05`) |
| **Agentes** | 1 (continuación dirigida) |
| **Skills** | — (protocolo CDAID aplicado directamente) |
| **Baseline** | 52 tests, ruff limpio, mypy limpio |
| **Post-corrección** | 54 tests, ruff limpio, mypy limpio |
| **Tasa SDD** | 100% (8/8) |
| **Veredicto** | **APROBADO** |

## 1. Checklist de Gate

### Funcional
- [x] Script `build_app.py` utiliza PyInstaller para empaquetar de forma contenida la UI.
- [x] Punto de entrada principal `zeroclick/ui/main.py` diseñado y probado.
- [x] Capacidad de firma de binarios implementada (`codesign --sign -`) de manera ad-hoc.
- [x] Prerequisitos (`darktable-cli`) verificados con alertas gráficas visuales (QMessageBox) antes de colgar/fallecer.

### Seguridad
- [x] Firma soportada: Parámetro para identidad personalizable evita errores de seguridad Gatekeeper al distribuir.

### Calidad
- [x] `ruff check .` limpio
- [x] `mypy` limpio (15 archivos fuente)
- [x] `pytest -x` → 54/54 tests pasando (verificación mockeada de shell subprocesos y Qt components).

### Arquitectura
- [x] Archivos de empaquetamiento mantenidos separados (vía `build_app.py`) que consumen el punto de entrada sin modificar el núcleo de `zeroclick`.

## 2. Conformidad SDD (Protocolo 8 Puntos, forma estándar)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | Mantenida la estructura de proyecto, scripts independientes. |
| P2 | CONFORME | Las fallas esperables (falta de darktable) muestran alertas UI en lugar de crashes de terminal (QMessageBox). |
| P3 | CONFORME | Cero dependencias rotas en CLI. |
| P4 | CONFORME | Parámetros extraídos (`identidad`, `app_path`). |
| P5 | CONFORME | Mocking en tests para herramientas de OS locales (`codesign`). |
| P6 | CONFORME | Tests de entrada (`test_main.py` y `test_build.py`) logrados. |
| P7 | CONFORME | Sin nuevos smells. |
| P8 | CONFORME | Documentación `SPRINT_05` actualizada y coherente. |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 8 |
| DIVERGENCIA JUSTIFICADA | 0 |
| DEFECTO | 0 |

**Tasa de paso**: 100% ✅

## 3. Reporte
El proceso de empaquetado se cubrió usando `PyInstaller` con compatibilidad directa vía un entrypoint específico (`zeroclick/ui/main.py`), permitiendo aislar la UI y sus warnings de dependencias gráficas, manteniendo un entorno limpio y asegurando que las importaciones de PySide6 no afecten el funcionamiento headless puro del CLI.
Se añadió lógica de firma ad-hoc compatible con las restricciones macOS usando `codesign`.

## 4. Correcciones Aplicadas
- Unificación en la importación de `QMessageBox` en `main.py` para cumplir las restricciones de 100 caracteres de Ruff (E501).

## 5. Hallazgos Diferidos
El certificado Apple ID / Developer Team no está presente por lo que la firma es "ad-hoc" (`-`). Al distribuir formalmente en un entorno productivo, será necesario exportar un developer identity para asegurar Notarización y que Gatekeeper apruebe la app. 

## 6. Veredicto
**APROBADO**. La Fase D (Distribución macOS) ha sido empaquetada. La meta principal del roadmap (Aplicación macOS local zero-click) se ha logrado exitosamente.

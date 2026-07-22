# Sprint 10 — Visualización amplia del visor y ordenamiento del backlog

**Fecha inicio**: 2026-07-22
**Fecha cierre**: 2026-07-22
**Estado**: COMPLETADO — ver [AUDIT_14](../validate/AUDIT_14_2026-07-22_GATE_I_CIERRE_FASE_I.md)
**Objetivo**: Que las imágenes del visor ocupen la mayor parte de la pantalla
disponible (resolver DIF-05-02 de raíz), reparto de ancho ajustable, superficie
del visor encapsulada de cara a la Fase J, y 2 cierres baratos de AUDIT_13.
**Planning**: `docs/plannings/PLANNING_06_2026-07-22_visualizacion-amplia.md` — Fase I
**Metodología**: SDD / CDAID v2

## Estado General

Sprint 10 (Fase I): `[████████████████████████████████████]` 100% (4/4 SPECs activos — I-04 saltado, no cuenta)

| SPEC | Total | Completados |
|------|:-----:|:-----------:|
| I-01 — Imagen amplia (stretch) | 1 | 1 |
| I-02 — Splitter ajustable | 1 | 1 |
| I-03 — Superficie encapsulada | 1 | 1 |
| I-04 — Chrome compacto (opcional) | — | **SALTADO** (decisión del usuario, 2026-07-22: I-01 ya se ve bien) |
| I-05 — Cierres baratos (DIF-05-03/04) | 1 | 1 |

Orden de ejecución: I-01 → verificación visual → decidir I-04 (**saltado**) → I-02 → I-03 → I-05
(ver Planning 06, §"Orden de ejecución recomendado").

## Baseline (antes de este sprint)

| Métrica | Valor |
|---|:---:|
| Tests automatizados | 133 |
| `ruff check` | limpio |
| `mypy` | limpio |

## Registro de Progreso

| Fecha | SPEC | Descripción | Tests |
|-------|------|-------------|:-----:|
| 2026-07-22 | SPEC-S10-I01 | `_panel()` y `VisorComparativo.__init__` en `visor.py`: `setStretch(1)` en `lbl_imagen` dentro de cada columna y en `layout_paneles` dentro del visor — causa raíz medida de DIF-05-02 (spike: 41%→80% del alto de ventana llega a la imagen) — commits `1bfefe9` (RED), `9b9335c` (GREEN). **Verificado visualmente en la Mac de 13" real** por el usuario: "mejoró muchísimo" | +1 |
| 2026-07-22 | SPEC-S10-I04 (decisión, sin código) | **Saltado**: tras ver I-01 en la Mac de 13" real, el usuario decidió que no hace falta comprimir más el chrome (títulos/márgenes/spacing) — I-04 era explícitamente condicional a esa verificación (Planning 06, D4). Sin commit — decisión de alcance | 0 |
| 2026-07-22 | SPEC-S10-I02 | `QSplitter` reemplaza el `QHBoxLayout` central (proporción 1:3 vía `setStretchFactor`); `_restaurar_estado_splitter()`/`_guardar_estado_splitter()` persisten la posición en `QSettings`, validando al restaurar (mismo patrón de DIF-04-08: estado corrupto o que colapsa el panel de controles se ignora) — commits `49979af` (RED), `20c92da` (GREEN, incluye fix de una fuga de `QSettings` entre 2 tests del mismo archivo, mismo patrón que AUDIT_13). **Verificado visualmente en la Mac de 13" real** (captura enviada al usuario, app dejada abierta para que probara arrastrar el divisor) | +5 |

| 2026-07-22 | SPEC-S10-I03 | `tests/test_arquitectura.py` (nuevo): guarda estructural que escanea `src/` y confirma que ningún módulo fuera de `visor.py` toca `lbl_original`/`lbl_imagen` (ya se cumplía, sin cambio de comportamiento). Docstring de `VisorComparativo` documenta el contrato público estable (`cargar_preview`) que la futura Fase J debe respetar — commit `a2129ca` | +1 |
| 2026-07-22 | SPEC-S10-I05 (DIF-05-03) | `_crear_carpeta_salida()` retorna `Result[None, str]` en vez de `bool` + `QMessageBox` mezclados; nuevo helper `_mostrar_error_si_fallo()` comparte la presentación del error entre `_procesar_lote()` y `_exportar_foto_actual()` — consistente con el patrón de `detectar_darktable()` — commits `fb31d2a` (RED), `4bb6f25` (GREEN) | +2 |
| 2026-07-22 | SPEC-S10-I05 (DIF-05-04) | `ETIQUETAS_FORMATO` (`model/orquestador.py`) es la única fuente de verdad; `FORMATOS_VALIDOS` se deriva de ahí y `combo_formato` de `app.py` se arma iterándola, reemplazando la tripleta hardcodeada — commit incluido en `4bb6f25` | +1 |
| 2026-07-22 | AUDIT_14 (Act) | Corrección de 2 DEFECTOS del Gate I: `_restaurar_estado_splitter()` crasheaba el arranque si `QSettings` devolvía un tipo inválido (`restoreState()` sin guard de tipo) — commits `69729fb` (RED), `7c412fd` (GREEN). `tests/test_ui_app_splitter.py` importaba `QSettings` a nivel de módulo, escapando el aislamiento de `conftest.py` y escribiendo en preferencias reales de macOS — **confirmado contaminado en esta máquina** (`com.zeroclick.ZeroClick.plist`), limpiado con autorización del usuario — commit `69729fb`. De paso, 2 hallazgos de documentación (`architect`): contrato del visor incompleto, márgenes del `QSplitter` no registrados como decisión — commit `7a0feb8` | +1 |

## Métricas de Verificación

| Métrica | Pre-Sprint | Final (4/4 SPECs + Act de AUDIT_14) | Delta |
|---------|:----------:|:-------------------------------------:|:-----:|
| Tests | 133 | 143 | +10 |
| `ruff check` | limpio | limpio | — |
| `mypy` | limpio | limpio | — |

## Auditorías

| Gate | Documento | Alcance | Veredicto |
|---|---|---|---|
| I | [AUDIT_14](../validate/AUDIT_14_2026-07-22_GATE_I_CIERRE_FASE_I.md) | I-01, I-02, I-03, I-05 (los 4 SPECs activos de la fase) | APROBADO — 87.5%, 2 DEFECTOS corregidos con TDD dentro del gate (uno confirmado con contaminación real en preferencias de macOS). **Cierra la Fase I** |

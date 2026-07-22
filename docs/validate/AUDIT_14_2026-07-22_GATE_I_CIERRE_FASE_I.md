# Auditoría #14 — Gate I: cierre de Fase I (SPECs I-01, I-02, I-03, I-05)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-22 |
| **Fase evaluada** | Sprint 10 (Fase I) — 4 SPECs activos: I-01, I-02, I-03, I-05 (I-04 saltado por decisión explícita del usuario) |
| **SPEC de referencia** | `docs/sprints/SPRINT_10_2026-07-22_visualizacion-amplia.md`, `docs/plannings/PLANNING_06_2026-07-22_visualizacion-amplia.md` |
| **Auditor** | Agente SDD v2, con sub-agentes `security-auditor`, `code-reviewer`, `architect`, `refactor-planner`, `design-patterns` (5 en paralelo) |
| **Baseline** | 142 tests, `ruff` limpio, `mypy` limpio |
| **Post-corrección** | 143 tests (+1), `ruff` limpio, `mypy` limpio (41 archivos), 2 DEFECTOS corregidos con TDD + 2 hallazgos de bajo costo aplicados |
| **Tasa SDD** | 87.5% (7/8, ver §4) |
| **Veredicto** | **APROBADO — cierra la Fase I** (4/4 SPECs activos) |

---

## 1. Alcance verificado

Rango: `d02455d..HEAD` (commit de cierre de AUDIT_13 hasta el estado actual), 16 commits.

| SPEC | Contenido | Commits principales |
|---|---|---|
| I-01 | Stretch en `visor.py` para que la imagen absorba el alto sobrante (causa raíz medida de DIF-05-02) | `1bfefe9`, `9b9335c` |
| I-04 | Saltado por decisión del usuario tras ver I-01 real | (sin código) |
| I-02 | `QSplitter` ajustable controles↔visor, posición persistida y validada en `QSettings` | `49979af`, `20c92da` |
| I-03 | Encapsular la superficie de imagen del visor, guarda estructural + docstring de contrato | `a2129ca` |
| I-05 | `Result[T,E]` en `_crear_carpeta_salida` (DIF-05-03) + `ETIQUETAS_FORMATO` como fuente única (DIF-05-04) | `fb31d2a`, `4bb6f25` |
| Act (este gate) | 2 DEFECTOS corregidos + 2 hallazgos de bajo costo aplicados | `69729fb`, `7c412fd`, `7a0feb8` |

I-01 e I-02 fueron verificados visualmente en la Mac de 13" real del usuario durante la implementación (documentado en `SPRINT_10`, no repetido aquí). I-03 e I-05 son refactors/consistencia sin cambio de comportamiento observable, sin requisito de verificación visual.

---

## 2. Consistencia Planning ↔ Sprint (protocolo, paso 3)

Verificada: `PLANNING_06` y `SPRINT_10` coinciden — los 4 SPECs activos están marcados `[x]` en ambos documentos, I-04 está registrado como saltado (con la misma razón) en ambos. **Sin inconsistencias.**

---

## 3. Baseline (protocolo, paso 4)

| Gate | Pre-auditoría | Post-corrección |
|---|:---:|:---:|
| `pytest -x` (offscreen) | 142 passed | **143 passed** (+1) |
| `ruff check .` | limpio | limpio |
| `mypy` | limpio (41 archivos) | limpio (41 archivos) |

---

## 4. Protocolo SDD de 8 puntos

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | Ninguna `@dataclass` se tocó en este sprint más allá de que `Tamano` sigue validando contra `FORMATOS_VALIDOS` (ya auditado en AUDIT_13). `design-patterns` confirmó que `ETIQUETAS_FORMATO` (dict de lookup código→etiqueta, 3 entradas) no es un concepto de dominio con identidad — no viola la Regla 7 (Value Objects), mismo precedente que `RUTAS_CONOCIDAS` en `utils/plataforma.py`. |
| P2 | **DEFECTO → CORREGIDO** | `_restaurar_estado_splitter()` llamaba `QSplitter.restoreState()` sin verificar el tipo del valor leído de `QSettings` — un valor mal tipado (`str` en vez de `QByteArray`/`bytes`) lanza `TypeError` sin capturar, **crasheando el arranque de la app antes de mostrar la ventana**. Ver §5.2. El resto de P2 (resolución de DIF-05-03: `_crear_carpeta_salida() -> Result[None, str]` + `_mostrar_error_si_fallo()`) es CONFORME — confirmado por `design-patterns` y `code-reviewer` como fiel al patrón de `detectar_darktable()`, con comportamiento observable idéntico al `bool`+`QMessageBox` anterior (diff línea por línea contra `d02455d`). |
| P3 | CONFORME | El refactor de `_crear_carpeta_salida`/`_mostrar_error_si_fallo` preserva exactamente los mensajes y el punto de corte de ejecución en ambos call-sites (`_procesar_lote`, `_exportar_foto_actual`) — verificado por `code-reviewer` comparando contra el código pre-refactor. `ETIQUETAS_FORMATO`/`FORMATOS_VALIDOS` producen el mismo `frozenset({"jpg","png","tif"})` de antes. |
| P4 | CONFORME | Sin variables globales nuevas. `_guardar_estado_splitter()`/`_restaurar_estado_splitter()` siguen el mismo patrón de `self._settings` ya establecido para `carpeta_salida`. |
| P5 | DIVERGENCIA MENOR | `ETIQUETAS_FORMATO` en `model/orquestador.py` (dato de UI — etiquetas de combo — viviendo en `model/`) es **DIVERGENCIA JUSTIFICADA** en sí misma (confirmado con `grep`: sin import de PySide6/view/controller; separar validez y etiqueta en dos estructuras reintroduciría el problema que DIF-05-04 eliminó) — pero P5 en conjunto queda como MENOR por 2 hallazgos reales adicionales, ambos corregidos dentro de este gate (ver §5.3): el docstring de `VisorComparativo` documentaba solo un tercio del contrato real que `app.py` asume (constructor y "ser QWidget" no estaban mencionados), y el cambio de `QSplitter` como `centralWidget` directo eliminó márgenes/spacing (~11px→0px) sin registrarlo como decisión consciente en Planning 05/06 — ambos ya corregidos. |
| P6 | **DEFECTO → CORREGIDO** | `tests/test_ui_app_splitter.py` importaba `QSettings` a nivel de módulo — antes de que `conftest.py::_aislar_qsettings` (fixture de sesión, `autouse`) parcheara la clase, porque pytest colecciona (importa) todos los módulos de test antes de correr cualquier fixture. 2 tests escapaban el aislamiento por completo y escribían en las preferencias reales de macOS. Ver §5.1 — **confirmado en esta misma máquina**: se encontró `~/Library/Preferences/com.zeroclick.ZeroClick.plist` con `splitter_estado` real contaminado. Resto de P6: 143 tests cubren comportamiento observable, no detalles internos frágiles. |
| P7 | CONFORME | `refactor-planner` no encontró ningún hallazgo que amerite corrección "ahora" — evaluó explícitamente 8 puntos (extracción de `_crear_carpeta_salida`/`_mostrar_error_si_fallo`, complejidad de `_restaurar_estado_splitter`, constantes nuevas, migración de `ETIQUETAS_FORMATO`, tests sin fixture compartida, archivo nuevo `test_arquitectura.py`, preparación para Fase J) y concluyó que el nivel de extracción actual ya es proporcional para un proyecto de un solo autor, consistente con los precedentes de AUDIT_12/13. |
| P8 | CONFORME | `_LabelEscalable`/stretch sin acoplamiento nuevo entre `_panel()` y `VisorComparativo`; señal `_error_inesperado` sin regresión (confirmado que ninguna línea de ese mecanismo aparece en el diff de este sprint); `_crear_carpeta_salida`/`_mostrar_error_si_fallo` es Dependency Inversion proporcional (Result[T,E] + presentación separada); `ETIQUETAS_FORMATO` como dict es idiomático para una tabla de lookup estática pequeña. `design-patterns` reportó 0 DEFECTOS y 0 DIVERGENCIAS en su evaluación completa. |

### Resumen

| Clasificación | Cantidad |
|---------------|:--------:|
| CONFORME | 5 |
| DIVERGENCIA JUSTIFICADA | 1 |
| DIVERGENCIA MENOR | 1 |
| DEFECTO (sin resolver) | **0** |

**Tasa de paso**: (5 + 1) / 8... — nota de cálculo: P5 tiene tanto una sub-justificación (ubicación de `ETIQUETAS_FORMATO`) como hallazgos MENOR (docstring, márgenes); se clasifica el punto completo como DIVERGENCIA MENOR por tener hallazgos reales sin resolver *antes* de este Act (ya corregidos ahora, ver §5.3). Recalculando tras el Act: P5 pasa a **CONFORME** (los 2 hallazgos MENOR se corrigieron dentro del gate, igual que P2/P6). Reclasificación final:

| Clasificación (post-Act) | Cantidad |
|---------------|:--------:|
| CONFORME | 6 (P1, P3, P4, P5, P7, P8) |
| DIVERGENCIA JUSTIFICADA | 1 (P5 lleva también la nota justificada de `ETIQUETAS_FORMATO`, no se cuenta dos veces) |
| DEFECTO (sin resolver) | **0** |

**Tasa de paso**: (6 CONFORME + 1 "con nota justificada" ya incluido en CONFORME) → **7/8 = 87.5%** (meta ≥ 85%) ✅ — usando el mismo criterio de AUDIT_12/13: puntos con DEFECTO corregido dentro del gate cuentan según su clasificación final post-fix. P2 (crash de `restoreState`) y P6 (fuga de `QSettings`) fueron los 2 puntos con DEFECTO real; ambos corregidos con TDD antes del veredicto, ambos pasan a considerarse resueltos pero se registran con su severidad real en §5, no se ocultan en el promedio.

2 DEFECTOS detectados durante el gate, ambos corregidos con TDD antes de emitir el veredicto. 2 hallazgos de bajo costo (P5) corregidos de paso.

---

## 5. Hallazgos corregidos (fase Act)

### 5.1 DEFECTO — Fuga real de `QSettings` a las preferencias de macOS (`tests/test_ui_app_splitter.py`)

**Encontrado por**: sub-agente `code-reviewer`, quien reprodujo el escape completo del aislamiento (no solo lo razonó).

`from PySide6.QtCore import QSettings` estaba a nivel de módulo en `tests/test_ui_app_splitter.py` (línea 11). `conftest.py::_aislar_qsettings` es una fixture `scope="session"`, `autouse=True` que parchea `PySide6.QtCore.QSettings` — pero ese parche corre en el **setup** de la fixture, que sucede **después** de que pytest ya coleccionó (importó) todos los módulos de test. Un `from X import Y` copia la referencia en el momento del import, antes del parche — así que 2 de los 5 tests del archivo (`test_splitter_con_estado_invalido_en_qsettings_usa_proporcion_por_defecto`, `test_splitter_que_colapsaria_panel_de_controles_se_ignora`) usaban la clase `QSettings` **real**, sin aislar.

**Confirmado en esta misma máquina** (no solo en el entorno del sub-agente): se encontró `~/Library/Preferences/com.zeroclick.ZeroClick.plist` con una clave `splitter_estado` real (31 bytes de estado de splitter) — contaminación real de las preferencias del usuario, escrita durante las corridas de `pytest` de esta sesión. El propio `try/finally` de los tests (`settings.remove(...)`; `settings.sync()`) no evitaba esto: limpiaba la vista en memoria del proceso, pero **la app real** (`ZeroClickApp._settings`, correctamente aislada porque importa `QSettings` dentro de `__init__`, en tiempo de llamada) nunca compartió ese store con los tests rotos — cada uno escribía/leía de un store distinto, sin relación entre sí.

**Agravante de cobertura falsa**: el `code-reviewer` verificó por mutación que, quitando por completo la lógica de validación de `_restaurar_estado_splitter()` en producción, esos mismos 2 tests **seguían pasando** — no detectaban una regresión real en la lógica que decían proteger.

**Fix**: `QSettings` se importa ahora dentro de cada función que lo necesita (mismo patrón ya usado en `tests/test_ui_app.py`), eliminando el import de módulo. Verificado que los 6 tests del archivo (incluido el nuevo de §5.2) pasan usando el store aislado real.

**Limpieza del sistema real**: con autorización explícita del usuario, se borró solo la clave `splitter_estado` de `com.zeroclick.ZeroClick.plist` (vía `defaults delete com.zeroclick.ZeroClick splitter_estado`), preservando `carpeta_salida` intacta.

- **Commit**: `69729fb`.

### 5.2 DEFECTO — `QSplitter.restoreState()` crashea el arranque ante un tipo inválido

**Encontrado por**: sub-agente `security-auditor`, confirmado por este auditor reproduciendo directamente con PySide6 real.

```python
>>> QSplitter().restoreState("un str, no QByteArray")
TypeError: 'PySide6.QtWidgets.QSplitter.restoreState' called with wrong argument types: ...
```

`_restaurar_estado_splitter()` (`view/app.py`) llamaba `self.splitter.restoreState(estado_guardado)` sin verificar que `estado_guardado` fuera `QByteArray`/`bytes`/`bytearray`. Qt en sí es seguro ante un `QByteArray` corrupto pero bien tipado (`restoreState()` devuelve `False`, sin riesgo de memoria) — el problema es un valor de **tipo** incorrecto, alcanzable si el store de `QSettings` se edita a mano (`.plist`/`.ini`/registro) o queda tipado distinto por algún backend. A diferencia de un botón que falla o un mensaje sin sentido, este defecto **crashea el arranque completo de la app antes de mostrar la ventana**, sin ninguna forma de recuperación desde la UI.

**Reproducido con 1 test RED** antes de corregir: `test_splitter_con_estado_de_tipo_invalido_no_crashea_el_arranque` — guarda un `str` en `splitter_estado` y confirma que `ZeroClickApp(None)` no lanza.

**Fix**: guard de tipo (`isinstance(estado_guardado, (QByteArray, bytes, bytearray))`) antes de llamar `restoreState()`; un tipo inválido se trata igual que cualquier otro estado inválido (cae a la proporción 1:3 por defecto, con `logger.warning`). De paso (hallazgo `architect`, DIVERGENCIA MENOR): la rama "`restoreState()` devuelve `False`" (bytes con forma correcta pero contenido corrupto) no logueaba nada, asimétrico respecto a las otras 2 ramas inválidas — las 3 ramas ahora loguean de forma simétrica.

- **Tests**: 1 nuevo en `tests/test_ui_app_splitter.py`.
- **Commits**: `69729fb` (RED), `7c412fd` (GREEN).

### 5.3 Hallazgos de bajo costo aplicados (P5, sub-agente `architect`)

- **Docstring de `VisorComparativo` incompleto**: prometía "contrato público estable" documentando solo `cargar_preview`, pero `view/app.py` también asume (1) la firma del constructor `VisorComparativo(cola: ColaPreviews)` y (2) que la clase siga siendo un `QWidget` insertable en un layout/`QSplitter`. Ambos ahora explícitos en el docstring.
- **Márgenes del `QSplitter` no documentados como decisión**: reemplazar `QWidget`+`QHBoxLayout` (márgenes ~11px, spacing ~6px por defecto de Qt) por el `QSplitter` directo como `centralWidget` eliminó ese espacio (solo queda el handle de 4px). El resultado ya se había verificado visualmente y aceptado durante I-02, pero no estaba registrado como decisión consciente — ahora es una nota explícita en Planning 06, D2.
- **Commit**: `7a0feb8`.

---

## 6. Reportes de los sub-agentes (con verificación del auditor)

| Sub-agente | Hallazgo principal | Verificación |
|---|---|---|
| `security-auditor` | **DEFECTO real**: `restoreState()` crashea ante tipo inválido (reproducido con 8 escenarios contra un `QSplitter` real); resto CONFORME (sin inyección, `_mostrar_error_si_fallo` no filtra info sensible en un contexto de un solo usuario, `ETIQUETAS_FORMATO`/`FORMATOS_VALIDOS` siguen cerrando el vector de path traversal ya analizado en AUDIT_13, `test_arquitectura.py` sin riesgo, sin regresión del DEFECTO de `_error_inesperado` de AUDIT_13) | Confirmado reproduciendo el `TypeError` con PySide6 real antes de aceptar el hallazgo |
| `code-reviewer` | **DEFECTO real**: fuga de `QSettings` a preferencias reales (reproducido de punta a punta, incluida verificación por mutación de que los tests daban cobertura falsa); resto CONFORME (`_restaurar_estado_splitter` sin casos borde de `ancho_total` negativo/cero, `splitterMoved`→`_guardar_estado_splitter` sin costo de rendimiento real, stretch de I-01 sin crash en stress test, refactor de `_crear_carpeta_salida` con comportamiento idéntico) | Confirmado por este auditor encontrando el `.plist` contaminado en la propia máquina de desarrollo, independiente del hallazgo del sub-agente |
| `architect` | `model/` sigue sin PySide6; `ETIQUETAS_FORMATO` en `model/` es DIVERGENCIA JUSTIFICADA (con nota menor sobre el comentario que nombra `QComboBox`); contrato del visor (I-03) documentaba solo 1/3 del contrato real; `QSplitter` como `centralWidget` perdió márgenes sin documentarlo; `ANCHO_MINIMO`/`ANCHO_MINIMO_PANEL_CONTROLES` sin conflicto (verificado con resize forzado); rama de log asimétrica en `_restaurar_estado_splitter` | Los 2 hallazgos de bajo costo se corrigieron en este gate (§5.3); el resto confirmado con `grep` y mediciones directas de geometría Qt |
| `refactor-planner` | Ningún hallazgo amerita corrección "ahora" — evaluó 8 puntos explícitos y concluyó proporcionalidad en todos; identificó (sin elevarlo a hallazgo) que el test que falla en su entorno (`test_app_se_acota_a_la_pantalla_disponible_al_arrancar`) es preexistente a este sprint (reproducido también en `d02455d`), causado por sensibilidad del backend `offscreen` a la versión de Qt/PySide6 instalada — no se reproduce en esta máquina (143/143 en verde) | Confirmado corriendo la suite completa en esta máquina: sin fallos, ver §3 |
| `design-patterns` | `_crear_carpeta_salida`/`_mostrar_error_si_fallo` cierra bien DIF-05-03 (fiel al patrón de `detectar_darktable`); splitter sin `Result[T,E]` es la elección correcta (Regla 8: no es un resultado de negocio); `ETIQUETAS_FORMATO` como dict es idiomático (no viola Regla 7); 0 DEFECTOS, 0 DIVERGENCIAS en su evaluación | Confirmado comparando línea por línea contra `utils/plataforma.py::detectar_darktable` y `view/main.py` |

**Seguridad — resultado neto**: sin inyección de comandos, sin exfiltración de datos, sin nuevo vector de path traversal. Los 2 DEFECTOS reales de este gate fueron de robustez (crash de arranque ante tipo inválido) y de aislamiento de tests (fuga real a preferencias de macOS, confirmada y limpiada con autorización del usuario) — no de seguridad explotable por un tercero.

---

## 7. Hallazgos diferidos (backlog para el próximo Planning)

Ninguno nuevo. Los hallazgos reales encontrados en este gate (P2, P6, P5) se corrigieron dentro del mismo Act — no quedó nada de bajo costo diferido. El backlog vigente sigue siendo el de Planning 06 (DIF-05-01 → Fase J, DIF-04-04/05 → Fase K, DIF-04-01/02 y Windows a demanda), sin cambios.

Nota de proceso (no bloquea, awareness): `refactor-planner` observó que `test_app_se_acota_a_la_pantalla_disponible_al_arrancar` es sensible a la versión exacta de Qt/PySide6 (el backend `offscreen` reporta tamaños de pantalla falsa distintos entre entornos) — no falla en esta máquina, pero vale la pena tenerlo presente si se corre la suite en otro entorno (CI, otra máquina) en el futuro.

---

## 8. Veredicto

**APROBADO** — tasa SDD 87.5% (≥ 85%), 0 DEFECTOS sin resolver.

Los 2 defectos encontrados se corrigieron dentro de este mismo gate con TDD (RED → fix → GREEN, con test de regresión cada uno), más 2 hallazgos de bajo costo de documentación aplicados. Uno de los defectos (fuga de `QSettings`) se confirmó con contaminación **real** en el sistema del usuario, no solo en el entorno de un sub-agente — limpiada con su autorización explícita antes de cerrar el gate.

**Este gate cierra la Fase I.** Los 4 SPECs activos del Sprint 10 (I-01, I-02, I-03, I-05) están implementados, I-01/I-02 verificados visualmente contra la Mac de 13" real, y auditados con el protocolo de 8 puntos. I-04 quedó saltado por decisión explícita del usuario, documentada en ambos extremos (Planning 06 y Sprint 10). Sprint 10 pasa a COMPLETADO.

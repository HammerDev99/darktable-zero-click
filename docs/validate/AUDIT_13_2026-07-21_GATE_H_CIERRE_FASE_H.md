# Auditoría #13 — Gate H: cierre de Fase H (SPECs H-01 a H-06)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-21 |
| **Fase evaluada** | Sprint 09 (Fase H) — los 6 SPECs completos: H-01, H-02, H-03, H-04, H-05, H-06 |
| **SPEC de referencia** | `docs/sprints/SPRINT_09_2026-07-20_empaquetado-identidad-ui-responsiva.md`, `docs/plannings/PLANNING_05_2026-07-20_empaquetado-identidad-ui-responsiva.md` |
| **Auditor** | Agente SDD v2, con sub-agentes `security-auditor`, `code-reviewer`, `architect`, `refactor-planner`, `design-patterns` (5 en paralelo) |
| **Baseline** | 132 tests, `ruff` limpio, `mypy` limpio |
| **Post-corrección** | 133 tests (+1), `ruff` limpio, `mypy` limpio (39 archivos), 2 DEFECTOS corregidos con TDD + 2 hallazgos de bajo costo aplicados |
| **Tasa SDD** | 87.5% (7/8, ver §4) |
| **Veredicto** | **APROBADO — cierra la Fase H** (6/6 SPECs) |

---

## 1. Alcance verificado

Primera auditoría completa de la Fase H — no hubo un gate parcial previo (a diferencia de la Fase G, que tuvo G1/G2/G3). Rango: `195fd90..HEAD`, 34 commits.

| SPEC | Contenido | Commits principales |
|---|---|---|
| H-01 | Nombre "Darktable Zero Click" en título/dock/`.app` | `1ef1799`, `4340344` |
| H-04 | Previews responsivos (`_LabelEscalable`) — incluye 2 correcciones reales tras verificación visual (bug de `SizePolicy`, proporción 1:3) | `69c0e6c`, `4fb423b`, `a042a80`, `5994f54`, `2a547b1`, `30fa1fc` |
| H-03 | Ventana acotada al 90% de la pantalla disponible | `e421515`, `bf5c3f6` |
| H-02 | Icono generado en código (`generar_icono.py`), `.icns`+`Info.plist` en el build | `2dcc5d9`, `4cb480a`, `a72743a` |
| H-05 | Robustez de E/S: whitelist `Tamano.formato`, `configurar_logging` resiliente, `mkdir` seguro, validación `QSettings`, excepciones en hilos | `a7ad7ee`, `d5b3fc4`, `4e69045`, `d5dc817`, `5b50c20`, `65349e9` |
| H-06 | `_flags_comunes` (dedup), marca de cierre de sesión | `00a6009`, `9c8a401`, `4a066a9`, `0778d34` |
| Act (este gate) | 2 DEFECTOS corregidos + 2 hallazgos de bajo costo aplicados | `fe89d34`, `4051fb8`, `dea797a` |

Todos los SPECs con criterio de verificación visual obligatoria (H-01, H-02, H-03, H-04, H-06) fueron verificados contra la Mac de 13" real del usuario durante la implementación — documentado con detalle en `SPRINT_09`, no repetido aquí.

---

## 2. Consistencia Planning ↔ Sprint (protocolo, paso 3)

Verificada: `PLANNING_05` y `SPRINT_09` coinciden — los 6 SPECs de la Fase H están marcados `[x]` en ambos documentos, con notas de verificación real en cada uno. El hallazgo abierto **DIF-05-02** (tamaño percibido de imagen, pendiente de revisión más profunda) está registrado consistentemente en ambos. **Sin inconsistencias.**

---

## 3. Baseline (protocolo, paso 4)

| Gate | Pre-auditoría | Post-corrección |
|---|:---:|:---:|
| `pytest -x` (offscreen) | 132 passed | **133 passed** (+1) |
| `ruff check .` | limpio | limpio |
| `mypy` | limpio (39 archivos) | limpio (39 archivos) |

---

## 4. Protocolo SDD de 8 puntos

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | `Tamano` sigue `@dataclass(frozen=True)` tras agregar `__post_init__` con `FORMATOS_VALIDOS`; inmutabilidad y comparación por valor intactas (confirmado por `architect` y `design-patterns` independientemente, y por `dataclasses.replace()` en `app.py:288` re-disparando la validación en vez de saltársela). |
| P2 | **DEFECTO → CORREGIDO** + DIVERGENCIA MENOR | Ver §5.1 para el DEFECTO (condición de carrera en `_error_inesperado`, corregido). Aparte, `_crear_carpeta_salida() -> bool` (`view/app.py`) mezcla captura de `OSError` con presentación de UI (`QMessageBox.critical` dentro de la función), inconsistente con el precedente `Result[T,E]` que ya usa `detectar_darktable()` para el mismo tipo de fallo (condición de entorno/IO). No es un defecto funcional — ambos call-sites están cubiertos por test — es una divergencia de vocabulario de diseño. Registrada como **DIF-05-03** (backlog). `generar_icns() -> Path \| None` en `build_app.py`, en cambio, sí distingue correctamente "no aplica en esta plataforma" (`None`, deliberado) de "falló de verdad" (excepción `CalledProcessError` sin capturar, ruidosa) — CONFORME, sin la ambigüedad que se sospechaba al encargar la revisión. |
| P3 | CONFORME | `_flags_comunes()` preserva exactamente el orden y contenido de flags de antes (diff línea por línea contra `195fd90`, confirmado por `code-reviewer` y `refactor-planner` independientemente). `Tamano.formato` con default `"jpg"` no rompe ningún call-site existente. `configurar_logging()` preserva el camino feliz exacto (orden de handlers no afecta comportamiento; verificado además que `RotatingFileHandler` abre el archivo de forma *eager* en el constructor, así que no hay estado "a medias" posible entre `mkdir` y `addHandler`). |
| P4 | CONFORME | `generar_icns(png_path, salida_icns, sistema=None)` sigue el mismo patrón de inyección por parámetro que `obtener_dir_logs(sistema=...)` ya establecido. Sin variables globales nuevas en ningún archivo tocado. |
| P5 | DIVERGENCIA JUSTIFICADA | El manejo de excepción nuevo en `tarea()` (`_procesar_lote`/`_exportar_foto_actual`) respeta al pie de la letra la decisión explícita de Planning 05 de **no** extraer el threading a `controller/` (DIF-04-04 sigue re-diferido) — confirmado contra el texto del planning. `src/assets/icon/generar_icono.py` (nuevo) vive fuera del paquete instalable (`pyproject.toml` solo incluye `model*/view*/controller*/utils*`) — el sub-agente `architect` lo señaló inicialmente como DIVERGENCIA MENOR por no calzar exacto con el precedente de `model/luts_personalizados.py` (que sí vive dentro de un paquete reconocido). Reclasificado a JUSTIFICADA por este auditor tras comparar contra el precedente más directo: es indistinguible en naturaleza de `config/build_app.py` (script de build-time-only, nunca importado en runtime, invocado por ruta) — mismo patrón ya aceptado en el repo, solo que co-ubicado con su output en vez de vivir en `config/`. |
| P6 | **DEFECTO → CORREGIDO** | Ver §5.2 (dos tests de H-05 escribían `carpeta_salida` en la `QSettings` de sesión compartida sin limpiar, contaminando tests posteriores según el orden de ejecución — reproducido y corregido). Resto de tests nuevos (133 en total, +31 de este sprint): verifican comportamiento observable (señales, estado de botones, contenido de listas de flags), no detalles internos frágiles. `tests/test_ui_app_ventana.py` usa correctamente el hecho documentado de que `offscreen` da una pantalla falsa de 800×800. |
| P7 | DIVERGENCIA JUSTIFICADA | `NOMBRE_MOSTRADO` en `config/build_app.py` duplica `NOMBRE_APP` de `view/app.py` con la razón ya documentada en el propio código (no acoplar el build a que `src/` esté en `sys.path`) — justificada. Dos hallazgos de bajo costo señalados por `refactor-planner` (imports locales de `Path` redundantes en `view/app.py`, y `"Darktable Zero Click"` duplicado sin razón entre `app.py`/`main.py`) se corrigieron dentro de este mismo gate — ver §5.3. `FORMATOS_VALIDOS` (`orquestador.py`) duplica de facto la misma tripleta ya hardcodeada en el combo de `app.py` — sin riesgo hoy (están en sync), pero es el mismo patrón de "un hecho, dos lugares"; registrado como **DIF-05-04** (backlog, no urgente). |
| P8 | CONFORME | `_LabelEscalable(QLabel)` es el patrón correcto para extender un widget Qt (encapsula estado + comportamiento de reescalado en la propia subclase, evaluado contra la alternativa de un Observer externo y descartada por peor encapsulación). La señal `_error_inesperado` como "red de seguridad" separada de las señales de negocio (`_progreso_foto`/`_lote_terminado`/`_foto_exportada`) es una separación de responsabilidades correcta. `_flags_comunes()` es un extract-function proporcionado — un Builder de comandos hubiera sido sobre-ingeniería para 2 call-sites y una sola rama condicional. Sin patrones GoF forzados donde el problema no lo amerita (mismo criterio que sentó AUDIT_12). |

### Resumen

| Clasificación | Cantidad |
|---------------|:--------:|
| CONFORME | 5 |
| DIVERGENCIA JUSTIFICADA | 2 |
| DIVERGENCIA MENOR | 1 |
| DEFECTO (sin resolver) | **0** |

**Tasa de paso**: (5 + 2) / 8 = **87.5%** (meta ≥ 85%) ✅
2 DEFECTOS detectados durante el gate, ambos corregidos con TDD antes de emitir el veredicto.

---

## 5. Hallazgos corregidos (fase Act)

### 5.1 DEFECTO — `_error_inesperado` no distinguía origen (lote vs. exportar)

**Encontrado por**: sub-agente `code-reviewer`, confirmado por este auditor leyendo `view/app.py` directamente antes de aceptar el hallazgo.

`_procesar_lote()` y `_exportar_foto_actual()` son operaciones independientes: ningún botón deshabilita al otro (`btn_procesar`/`btn_exportar_foto` se controlan por separado), así que nada impide iniciar una exportación individual mientras un lote sigue corriendo en background. Ambos flujos, sin embargo, compartían una única señal `_error_inesperado(str)` y un único handler `_on_error_inesperado()` que tocaba **incondicionalmente** el estado de ambas operaciones:

```python
def _on_error_inesperado(self, mensaje: str):
    self.btn_procesar.setEnabled(True)
    self.btn_exportar_foto.setEnabled(True)
    if self._dialogo_lote is not None:
        self._dialogo_lote.reject()
        self._dialogo_lote = None
    QMessageBox.critical(self, "Error inesperado", mensaje)
```

Si el hilo de **exportar** reventaba con una excepción mientras un **lote** seguía en curso (`_dialogo_lote` no es `None`), este handler cerraba y anulaba el diálogo de progreso del lote — que seguía corriendo, ajeno a que su UI fue destruida. El usuario vería el diálogo de progreso desaparecer a mitad de un lote que no había fallado.

**Reproducido con 1 test RED** antes de corregir: `test_error_en_exportar_no_toca_el_dialogo_de_lote_en_curso` — simula un lote en curso (`_dialogo_lote` con un objeto falso que registra si se llamó `.reject()`) y dispara un fallo en el hilo de exportar; confirmó que el diálogo del lote se anulaba incorrectamente.

**Fix**: la señal pasó a `Signal(str, str)` — `(origen, mensaje)`, con `origen` en `{"lote", "exportar"}`. `_on_error_inesperado()` ahora solo toca el botón/diálogo del origen que realmente falló.

- **Tests**: 1 nuevo en `tests/test_ui_app.py`, más los 2 preexistentes de H-05 (`test_procesar_lote_excepcion_en_hilo_...`, `test_exportar_foto_excepcion_en_hilo_...`) siguen en verde sin modificación de sus aserciones.
- **Commits**: `fe89d34` (RED), `4051fb8` (GREEN).

### 5.2 DEFECTO — 2 tests de H-05 contaminaban `QSettings` entre tests

**Encontrado por**: sub-agente `code-reviewer`, reproducido por este auditor corriendo los tests en el orden exacto que el sub-agente describió.

`test_carpeta_salida_invalida_en_qsettings_se_ignora` y `test_carpeta_salida_valida_en_qsettings_se_restaura` (ambos de H-05, DIF-04-08) escriben `carpeta_salida` directo en la `QSettings` aislada por `conftest.py::_aislar_qsettings` — pero esa fixture es **`scope="session"`** (el `.ini` persiste durante toda la corrida), y ninguno de los dos tests limpiaba la clave al terminar.

**Reproducido**: corriendo `test_carpeta_salida_valida_en_qsettings_se_restaura` seguido de `test_qsettings_esta_aislado_de_las_preferencias_reales` (guarda de regresión de AUDIT_11/DEFECTO-02), este último **fallaba** — heredaba la `carpeta_salida` que el primero había dejado escrita. Con la suite completa en orden de archivo no fallaba (por casualidad de qué test se declara primero), pero era una dependencia de orden real, no un diseño robusto — irónicamente rompía exactamente el test que existe para evitar que la suite contamine estado entre corridas.

**Fix**: ambos tests envuelven su aserción en `try/finally`, limpiando la clave (`settings.remove("carpeta_salida"); settings.sync()`) sin importar el resultado.

- **Commit**: `fe89d34` (test + fix en el mismo commit, dado que es una corrección de código de test, no de producción).
- **Verificado**: re-ejecutados los 3 tests relevantes en el orden que antes fallaba — los 3 pasan.

### 5.3 Hallazgos de bajo costo aplicados (recomendación de `refactor-planner`)

- **Imports locales redundantes de `Path`**: `view/app.py` ganó `from pathlib import Path` a nivel de módulo en este mismo sprint (para el type hint de `_crear_carpeta_salida`), dejando 6 imports locales idénticos dentro de métodos verdaderamente redundantes (no es el patrón general de imports inline de PySide6 que sí es proporcional dejar — es dead-weight literal introducido por este sprint). Eliminados.
- **`"Darktable Zero Click"` duplicado sin razón**: `view/main.py` ya centralizaba el nombre en `NOMBRE_APP`, pero `view/app.py:setWindowTitle(...)` usaba el string literal suelto en vez de esa constante — a diferencia de la duplicación en `config/build_app.py` (que sí tiene su razón documentada), esta no tenía justificación y ambos archivos ya están en el mismo paquete. Movido `NOMBRE_APP` a `view/app.py` (donde se usa como `setWindowTitle`); `view/main.py` lo importa.
- **Commit**: `dea797a`.

---

## 6. Nota de seguridad adicional (no era un defecto, pero vale la pena registrarla)

El sub-agente `security-auditor` profundizó más de lo que documentaba el propio commit de DIF-04-10 (whitelist de `Tamano.formato`): AUDIT_12 había confirmado que `Path.with_suffix()` en `_ejecutar_grupo()` ya rechazaba separadores de ruta (`ValueError`), cerrando un vector de path traversal ahí. Pero `_exportar_foto_actual()` en `view/app.py` construye la ruta de salida por interpolación de string cruda (`carpeta_salida / f"{foto.stem}_{look.slug}.{formato}"`), **sin** pasar por `with_suffix()` — un `formato` con `../` habría escapado `carpeta_salida`. Hoy es inalcanzable vía UI (el combo solo ofrece 3 valores fijos), y la nueva whitelist en `Tamano.__post_init__` cierra esa segunda ruta estructuralmente, porque `dataclasses.replace(..., formato=formato)` (que dispara la validación) corre antes de construir la ruta peligrosa. No es un DEFECTO — no hay ruta de explotación hoy — pero es una razón real y verificada para no revertir la whitelist en el futuro, más allá de lo que su propio comentario en el código documenta.

---

## 7. Reportes de los sub-agentes (con verificación del auditor)

Los 5 reportes se contrastaron contra el código antes de incorporarse.

| Sub-agente | Hallazgo principal | Verificación |
|---|---|---|
| `security-auditor` | Sin inyección de shell en los 3 `subprocess.run` nuevos de `generar_icns()` (siempre `list[str]`); `plistlib` no ejecuta código al deserializar; TOCTOU en la validación de `QSettings` presente pero no explotable (revalidación real en el punto de uso); segundo vector de path traversal en `_exportar_foto_actual()` cerrado estructuralmente por la whitelist (ver §6) | Confirmado reproduciendo en vivo (`Path.with_suffix`, interpolación de ruta con `../`) y con `grep -rn "shell=True"` sobre todo el diff |
| `code-reviewer` | **2 DEFECTOS reales** (condición de carrera en `_error_inesperado`, fuga de `QSettings` entre tests); `_LabelEscalable` sin riesgo de recursión (`SizePolicy.Ignored` lo neutraliza); `configurar_logging()` preserva el camino feliz | Ambos DEFECTOS reproducidos por el propio sub-agente con código ejecutado, y re-confirmados por este auditor antes de corregir |
| `architect` | `model/` sigue sin PySide6; `Tamano` sigue frozen; el manejo de excepción en hilos respeta la decisión de no extraer threading a `controller/`; `generar_icono.py` fuera del paquete instalable (señalado como MENOR, reclasificado a JUSTIFICADA por este auditor, ver P5) | Confirmado con `grep -rn "PySide6\|from view\|from controller" src/model/` y ejecutando `PackageFinder.find()` de setuptools directamente |
| `refactor-planner` | No forzar abstracción entre `_procesar_lote`/`_exportar_foto_actual` (proporcional); `_flags_comunes` sin código muerto; 2 hallazgos "AHORA" (imports redundantes, nombre duplicado) — aplicados en este gate; `FORMATOS_VALIDOS` duplica el combo de formato (diferido, DIF-05-04); DIF-05-02 bien aislado para retomarse | Los 2 hallazgos "ahora" verificados con `ruff check`/`mypy` tras aplicarlos |
| `design-patterns` | `_LabelEscalable`, señal `_error_inesperado`, `Tamano.__post_init__`, `_flags_comunes()` y `generar_icono.py` — todos CONFORME; `_crear_carpeta_salida() -> bool` inconsistente con el precedente `Result[T,E]` de `detectar_darktable()` (DIVERGENCIA MENOR, DIF-05-03); `generar_icns() -> Path \| None` correctamente distingue "no aplica" de "falló" (no había la ambigüedad que se sospechaba) | Confirmado leyendo `utils/plataforma.py::detectar_darktable` como precedente directo |

**Seguridad — resultado neto**: sin inyección de comandos, sin deserialización insegura, sin exfiltración de datos (logs siguen solo en `~/Library/Logs/ZeroClick/`, local). Los 2 DEFECTOS reales de este gate fueron de robustez de concurrencia UI y de aislamiento de tests, no de seguridad explotable.

---

## 8. Hallazgos diferidos (backlog para el próximo Planning)

| ID | Hallazgo | Origen |
|----|----------|--------|
| DIF-05-01 | Visor con zoom/pan (`QGraphicsView`) | Ya registrado en Planning 05 (decisión del usuario) |
| DIF-05-02 | Tamaño percibido de imagen en el visor, ajuste pendiente tras H-03/H-04 | Ya registrado en Planning 05 (decisión del usuario) |
| DIF-05-03 | `_crear_carpeta_salida() -> bool` mezcla captura de `OSError` con presentación de `QMessageBox`, inconsistente con el precedente `Result[T,E]` de `detectar_darktable()`. Un `Result[None, OSError]` + helper compartido de presentación preservaría DRY y la convención | AUDIT_13 / `design-patterns` |
| DIF-05-04 | `FORMATOS_VALIDOS` (`model/orquestador.py`) duplica de facto la tripleta ya hardcodeada en `combo_formato` de `view/app.py` — hoy en sync, pero "un hecho, dos lugares"; si se agrega un formato nuevo hay que recordar tocar ambos | AUDIT_13 / `refactor-planner` |

Los ya existentes de Planning 05 (DIF-05-01, DIF-05-02) siguen vigentes sin cambios — este gate no los resuelve ni los agrava.

---

## 9. Veredicto

**APROBADO** — tasa SDD 87.5% (≥ 85%), 0 DEFECTOS sin resolver.

Los 2 defectos encontrados se corrigieron dentro de este mismo gate con TDD (RED → fix → GREEN, con test de regresión cada uno), más 2 hallazgos de bajo costo aplicados por convergencia de recomendación explícita.

**Este gate cierra la Fase H.** Los 6 SPECs del Sprint 09 (H-01 a H-06) están implementados, verificados visualmente contra la Mac de 13" real donde el propio Planning 05 lo exigía (H-01, H-02, H-03, H-04, H-06), y auditados con el protocolo de 8 puntos. Sprint 09 pasa a COMPLETADO.

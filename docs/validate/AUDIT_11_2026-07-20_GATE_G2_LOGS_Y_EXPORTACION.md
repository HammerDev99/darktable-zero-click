# Auditoría #11 — Gate G2: re-auditoría de Logs y Exportación (SPECs G-01, G-05, G-06)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-20 |
| **Fase evaluada** | Sprint 08 (Fase G) — avance parcial: SPECs G-01, G-05, G-06. G-02, G-03 y G-04 siguen sin implementar |
| **SPEC de referencia** | `docs/sprints/SPRINT_08_2026-07-20_logs-progreso-exportacion.md`, `docs/plannings/PLANNING_04_2026-07-20_logs-progreso-exportacion.md` |
| **Auditor** | Agente SDD v2, con sub-agentes `security-scanner`, `code-reviewer`, `senior-architect`, `refactor-planner`+`design-patterns` |
| **Relación con AUDIT_10** | Re-auditoría del mismo alcance. `AUDIT_10` está **superada** por este documento (ver §1) — se conserva como registro histórico, no se edita |
| **Baseline** | 70 tests, `ruff` limpio, `mypy` limpio (verificado independientemente, coincide con lo declarado por AUDIT_10) |
| **Post-corrección** | 74 tests, `ruff` limpio, `mypy` limpio, 3 DEFECTOS corregidos con TDD |
| **Tasa SDD** | 87.5% (7/8) |
| **Veredicto** | **APROBADO** (con condición explícita, ver §8) |

---

## 1. Por qué existe esta re-auditoría (y qué falló en AUDIT_10)

`AUDIT_10` declaró **0 DEFECTOS** y aprobó el gate. Esta re-auditoría encuentra
**3 DEFECTOS reales**, todos verificados empíricamente (no por lectura de
código). La causa raíz del falso negativo es concreta y vale registrarla porque
es un modo de fallo repetible del proceso, no un descuido aislado:

**AUDIT_10 auditó contra un enunciado de SPEC que había sido modificado para
coincidir con lo implementado.** El texto de la fila G-01 del Planning 04 fue
reescrito en el mismo commit que marcó la SPEC como hecha (`25ade07`),
eliminando del enunciado tres exigencias que nunca se implementaron:

| Texto original (commit `03942b6`) | Texto tras marcarla `[x]` (`25ade07`) | ¿Implementado? |
|---|---|---|
| "cada invocación de darktable-cli (**comando**, duración, código de salida)" | "duración/resultado de cada `darktable-cli`" | comando: **no** |
| "…, **arranque/cierre de la app**" | "conectado en `main()` y `iniciar_app()`" | arranque/cierre: **no** (conectar el logger ≠ registrar el arranque) |
| "por `logger.info/**warning**/error`" | "por `logger.info/error`" | `logger.warning`: **no** se usa en ninguna parte |

Auditar contra el texto recortado hace que el resultado sea CONFORME por
construcción. **Lección de proceso**: al marcar una SPEC como `[x]`, el
enunciado de "Cambios requeridos" es inmutable; lo que se ajusta es el estado y,
si algo no se hizo, se declara como diferido con su razón — nunca se reescribe
el requisito para que calce con el código.

Un segundo factor: AUDIT_10 verificó los criterios por lectura de código
("P6 CONFORME — 70 tests pasan"). Los 3 defectos de este gate solo aparecen al
**ejecutar**: dos requirieron un experimento con canario y una captura de
`caplog` al nivel real de configuración.

---

## 2. Consistencia Planning ↔ Sprint (protocolo, paso 3)

Verificada: `PLANNING_04` y `SPRINT_08` coinciden — G-01, G-05 y G-06 marcados
`[x]` en ambos; G-02, G-03 y G-04 pendientes en ambos. **Sin inconsistencias.**

**Observación de proceso**: el protocolo pide auditar una fase *completada*, y
Sprint 08 está al 33% (2/6 SPECs). Esto es una auditoría de avance parcial,
igual que AUDIT_10. Es legítimo, pero implica que **el Gate de la Fase G no
está cerrado**: al terminar G-02/G-03/G-04 hará falta un gate final que cubra
el sprint completo, incluida la interacción entre SPECs (p. ej. G-04 reutiliza
`procesar_imagen`, cuyo logging cambió en este gate).

---

## 3. Baseline (protocolo, paso 4)

| Gate | Pre-auditoría | Post-correcciones |
|---|:---:|:---:|
| `pytest -x` | 70 passed | **74 passed** (+4) |
| `ruff check .` | limpio | limpio |
| `mypy` | limpio (35 archivos) | limpio (36 archivos) |

---

## 4. Protocolo SDD de 8 puntos

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | `Tamano` y `Look` siguen `@dataclass(frozen=True)`. No se introdujeron DTOs nuevos. `logging_config.py` no aporta estado mutable compartido más allá del registro de `logging`, que es del stdlib. |
| P2 | DIVERGENCIA JUSTIFICADA | `procesar_imagen`/`ejecutar_lote` siguen devolviendo `tuple[Path, bool, str]` en vez de `Result[T,E]`. Deuda preexistente aceptada desde AUDIT_08 §5; este sprint no la agravó y cambiarla movería 74 tests sin necesidad funcional. |
| P3 | CONFORME | Retrocompatibilidad verificada: `al_completar` sigue siendo opcional; sin elegir carpeta/resolución el comportamiento es idéntico al previo (`or DIR_SALIDA`, combo con `SOCIAL` primero); el CLI conserva su salida por stdout vía el handler de consola. |
| P4 | CONFORME | `dt_cli` se inyecta por constructor (`ZeroClickApp(dt_cli)`) y `obtener_dir_logs(sistema=None)` replica el patrón inyectable de `detectar_darktable(sistema=None)`. Sin globals nuevos en el camino de datos. |
| P5 | DIVERGENCIA MENOR | `view/app.py::_procesar_lote` instancia `threading.Thread` directamente en la vista, en vez de delegar en `controller/` como ya hace `ColaPreviews` para previews. **Confirmado como preexistente del Sprint 06**, no introducido aquí: este sprint solo añadió la lectura de dos widgets a la misma llamada. Ya rastreado como DIF-04-04. |
| P6 | **DEFECTO → CORREGIDO** | Un criterio de aceptación marcado `[x]` no se cumplía, y ningún test cubría la función real (todos mockeaban `procesar_imagen`). Ver §5, DEFECTO-01. Corregido con TDD. |
| P7 | CONFORME | Sin smells nuevos relevantes. El "God module" de `orquestador.py` (preexistente, AUDIT_08/09) **no se agravó**: el sprint sumó ~9 líneas de observabilidad transversal, no responsabilidades de dominio. Hallazgos menores (imports dentro de métodos, `__init__` largo, duplicación de `self.carpeta_salida or DIR_SALIDA`) quedan como mejora estética, no bloqueante. |
| P8 | CONFORME | `logging_config.py` es infraestructura genérica correctamente ubicada en `utils/` (solo stdlib, cero imports internos). El grafo de dependencias `view → controller → model → utils` se mantiene sin ciclos ni imports hacia arriba. |

### Resumen

| Clasificación | Cantidad |
|---------------|:--------:|
| CONFORME | 6 |
| DIVERGENCIA JUSTIFICADA | 1 |
| DIVERGENCIA MENOR | 1 |
| DEFECTO (sin resolver) | **0** |

**Tasa de paso**: (6 + 1) / 8 = **87.5%** (meta ≥ 85%) ✅
3 DEFECTOS detectados durante el gate, los 3 corregidos con TDD antes de emitir el veredicto.

---

## 5. DEFECTOS encontrados y corregidos (fase Act)

Cada uno se demostró primero con un experimento o un test RED, se corrigió, y
se dejó un test que falla si el problema reaparece.

### DEFECTO-01 — El éxito de `procesar_imagen()` no quedaba registrado

**Criterio incumplido** (SPRINT_08, G-01, marcado `[x]`): *"Una invocación de
`procesar_imagen()` (mockeada en test) deja un registro `info`/`error` según el
resultado."*

El camino de éxito usaba `logger.debug(...)`, y `configurar_logging()` fija el
nivel en `INFO` — el mensaje se descartaba siempre. Demostrado ejecutando
`procesar_imagen` real con `subprocess.run` mockeado y un handler de captura a
nivel INFO: **0 registros**.

**Impacto real** (no solo formal): `controller/motor_previews.py::generar_preview`
llama a `procesar_imagen()` **directo, sin pasar por `ejecutar_lote()`**. Los
previews son la invocación más frecuente de darktable en la app, y en éxito no
dejaban ninguna traza. El `[OK]` visible en los logs venía de `ejecutar_lote`,
que el preview nunca ejecuta. Además comprometía a futuro a G-04, que según el
Planning reutilizará `procesar_imagen()` directo.

- **Fix**: `logger.debug` → `logger.info` (`src/model/orquestador.py`).
- **Test**: `test_procesar_imagen_registra_exito_a_nivel_info` — ejercita la función real, no un mock de sí misma.
- **Commit**: `8360d37`

### DEFECTO-02 — La suite de tests escribía fuera de `tmp_path`

`ZeroClickApp.__init__` construye `QSettings("ZeroClick","ZeroClick")` **real** y
ningún test lo aislaba. Con una preferencia de carpeta de salida guardada,
`_procesar_lote()` ejecuta `carpeta_salida.mkdir(parents=True, exist_ok=True)`
sobre esa ruta real.

**Demostrado con canario**: se sembró la preferencia apuntando a una ruta
inexistente, se corrió `pytest tests/test_ui_app.py`, y **la suite creó el
directorio** fuera de `tmp_path`. Tras el fix, el mismo canario ya no se
dispara.

Es exactamente la misma clase de bug que **G-00** (tests que sobrescribían los
XMP reales de `src/assets/presets/`, corrompiendo dos escenas en cada corrida).
Que reaparezca en el mismo sprint indica que la lección de G-00 no se
generalizó a *todo* estado global del usuario, solo a los archivos del repo.

- **Fix**: `tests/conftest.py` con fixture `autouse` de sesión. En macOS `setDefaultFormat` **no** basta — `QSettings(org, app)` usa `NativeFormat` y lo ignora (verificado); se sustituye la clase por una factory que fuerza `IniFormat`, formato que sí respeta `setPath`.
- **Test**: `test_qsettings_esta_aislado_de_las_preferencias_reales` — guarda de regresión: falla si alguien retira la fixture, en vez de que la suite ensucie la máquina en silencio.
- **Commit**: `8360d37`

### DEFECTO-03 — Spec drift: el requisito se recortó en vez de completarse

Descrito en §1. Corrección en dos partes:

- **Implementado lo que faltaba y era barato**: marca `--- sesion iniciada ---` en el archivo de log (no en consola, donde sería ruido para el CLI). Sin ella, el archivo rotado mezcla ejecuciones sin frontera visible. También se añadió el **comando completo** al registro de error: sin él, reproducir un fallo a mano exige reconstruir ~15 flags leyendo el código.
- **Restaurado el enunciado honesto** en `PLANNING_04`, marcando ítem por ítem qué se cumple y qué se difiere (el "cierre" de la app → DIF-04-06, con su razón).
- **Tests**: `test_configurar_logging_registra_el_arranque_de_sesion`, `test_procesar_imagen_registra_el_comando_al_fallar`.
- **Commits**: `8360d37`, `52ffbe3`

---

## 6. Reportes de los sub-agentes (con verificación del auditor)

Los cuatro reportes se contrastaron contra el código antes de incorporarse. Dos
afirmaciones no sobrevivieron la verificación y se corrigen aquí:

| Sub-agente | Afirmación | Verificación |
|---|---|---|
| `security-scanner` | "[HIGH] `mkdir` sin protección **crashea el hilo de procesamiento**; la UI se queda congelada esperando resultado" | **Inexacta**. `mkdir` ocurre en el hilo de UI, *antes* de `setEnabled(False)` y antes de crear el hilo. Un `OSError` sale del slot de Qt: no hay hilo ni diálogo abiertos, el botón queda habilitado. El riesgo real (excepción sin mensaje al usuario) existe, pero el modo de fallo descrito no. Registrado con su severidad real → DIF-04-07 |
| `security-scanner` | "[CRITICAL] `configurar_logging()` sin `try/except` → crash antes de la UI" | **Real pero sobrevalorado como CRITICAL** para el contexto: requiere un `$HOME` no escribible. Se acepta como hallazgo de robustez → DIF-04-07 |
| `code-reviewer` | Nivel de log en éxito + `QSettings` sin aislar | **Confirmado empíricamente**. Origen de DEFECTO-01 y DEFECTO-02 |
| `senior-architect` | `threading.Thread` en la vista es deuda **preexistente**, no regresión; logger como singleton de módulo es **aceptable** | **Confirmado**. El argumento sobre el logger es correcto: `logging.getLogger(name)` es una búsqueda en el registro del stdlib, no una dependencia de negocio; la Regla 8 de CLAUDE.md apunta a valores que cambian qué se prueba (`darktable_cli`), no a observabilidad transversal |
| `refactor-planner` | God module **NEUTRAL**, no agravado; hallazgos restantes estéticos | **Confirmado** con el diff: el sprint sumó ~9 líneas de logging, sin responsabilidades nuevas |

**Seguridad — resultado neto**: sin fuga de PII. Todas las llamadas a `logger.*`
usan `entrada.name` (basename), no rutas absolutas con el nombre de usuario. La
única excepción introducida en este gate es el comando completo en el registro
de **error**, que sí incluye rutas absolutas — decisión consciente: el archivo
de log es local, nunca se transmite (DIF-04-03 descartó el envío externo), y sin
el comando el registro de error no permite reproducir el fallo. Sin path
traversal: las rutas provienen de `QFileDialog` y de `Path.stem`/`look.slug`.

---

## 7. Hallazgos diferidos (backlog para el próximo Planning)

Registrados en `PLANNING_04` §Hallazgos Diferidos:

| ID | Hallazgo | Origen |
|----|----------|--------|
| DIF-04-04 | Extraer `threading.Thread` de `view/app.py` hacia `controller/` | AUDIT_10, reconfirmado aquí como preexistente del Sprint 06 |
| DIF-04-05 | Extraer CLI (`cmd_*`, `main()`) fuera de `model/orquestador.py` (19 `print()` residuales) | AUDIT_10 |
| DIF-04-06 | Registrar el **cierre** de la app | AUDIT_11 |
| DIF-04-07 | Capturar `OSError` al crear directorios (logs y carpeta de salida) | AUDIT_11 / `security-scanner` |
| DIF-04-08 | Validar la carpeta de `QSettings` al restaurarla | AUDIT_11 / `security-scanner` |

Mejoras estéticas no registradas como backlog formal por bajo retorno en un
proyecto de un solo autor: imports dentro de métodos en `app.py` (el archivo es
consistente consigo mismo), `__init__` de 73 líneas, duplicación de
`self.carpeta_salida or DIR_SALIDA` en dos métodos.

---

## 8. Veredicto

**APROBADO** — tasa SDD 87.5% (≥ 85%), 0 DEFECTOS sin resolver.

Los tres defectos encontrados se corrigieron dentro de este mismo gate con
TDD (RED → fix → GREEN), cada uno con un test de regresión, y se verificaron
end-to-end contra `darktable-cli` real: el log en disco muestra ahora marca de
sesión, inicio de lote, duración por invocación y resumen final.

**Condición explícita**: este gate cubre 3 de las 6 SPECs del Sprint 08. **No
cierra la Fase G.** Al completar G-02, G-03 y G-04 se requiere un gate final
del sprint, con atención particular a que G-04 reutiliza `procesar_imagen()`
—cuyo contrato de logging cambió aquí— y a que G-03 reescribe `ejecutar_lote()`,
donde vive el registro de inicio/fin de lote.

**Recomendación de proceso** (fuera del veredicto, dirigida al siguiente ciclo):
las SPECs marcadas `[x]` deberían verificarse ejecutando su criterio, no
leyéndolo. Los 3 defectos de este gate pasaron inadvertidos a una auditoría
previa que revisó el mismo código sin ejecutarlo.

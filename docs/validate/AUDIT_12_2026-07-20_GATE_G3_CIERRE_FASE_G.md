# Auditoría #12 — Gate G3: cierre de Fase G (SPECs G-02, G-03, G-04)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-20 |
| **Fase evaluada** | Sprint 08 (Fase G) — SPECs G-02, G-03, G-04 (las tres restantes tras AUDIT_11, que aprobó G-01/G-05/G-06) |
| **SPEC de referencia** | `docs/sprints/SPRINT_08_2026-07-20_logs-progreso-exportacion.md`, `docs/plannings/PLANNING_04_2026-07-20_logs-progreso-exportacion.md` |
| **Auditor** | Agente SDD v2, con sub-agentes `security-auditor`, `code-reviewer`, `architect`, `refactor-planner`, `design-patterns` (5 en paralelo) |
| **Relación con AUDIT_11** | Consolida el cierre de Fase G que AUDIT_11 dejó explícitamente pendiente ("no cierra la Fase G, faltan G-02/G-03/G-04") |
| **Baseline** | 100 tests, `ruff` limpio, `mypy` limpio |
| **Post-corrección** | 102 tests (+2), `ruff` limpio, `mypy` limpio, 1 DEFECTO corregido con TDD |
| **Tasa SDD** | 87.5% (7/8) |
| **Veredicto** | **APROBADO — cierra la Fase G** (6/6 SPECs) |

---

## 1. Alcance verificado

Commits auditados (posteriores a AUDIT_11, que cerró G-01/G-05/G-06):

| Commit | SPEC | Contenido |
|---|---|---|
| `2535f39`, `74225d2`, `9a4679c` | G-02 | `modulos_de_look()`, barra indeterminada en `VisorComparativo` |
| `2682f9c`, `5c1db8f` | G-04 (modelo) | `Tamano.formato`, `--out-ext` en `procesar_imagen()` |
| `2ad9e80` | G-04 (UI) | Botón "Exportar foto actual" + combo de formato en `ZeroClickApp` |
| `d7e8e35` | G-03 | `_ejecutar_grupo()`: agrupar `ejecutar_lote()` por look, modo carpeta |
| `299abbb` | Act (este gate) | Fix del DEFECTO de este mismo documento |

G-02 ya tenía verificación real documentada en su propia entrada del Sprint
(captura de pantalla contra `darktable-cli` real). G-03 y G-04 se verificaron
también contra el binario real durante su implementación (ver sus entradas en
`SPRINT_08`); este gate añade la revisión multi-agente de 8 puntos que
faltaba sobre ese código ya funcional.

---

## 2. Consistencia Planning ↔ Sprint (protocolo, paso 3)

Verificada: `PLANNING_04` y `SPRINT_08` coinciden — los 6 SPECs de la Fase G
(`G-00` a `G-06`, con G-00 fuera del conteo por resuelto antes del sprint)
están marcados `[x]` en ambos documentos, con notas de verificación real en
cada uno. **Sin inconsistencias.**

---

## 3. Baseline (protocolo, paso 4)

| Gate | Pre-auditoría | Post-corrección |
|---|:---:|:---:|
| `pytest -x` | 100 passed | **102 passed** (+2) |
| `ruff check .` | limpio | limpio |
| `mypy` | limpio (36 archivos) | limpio (36 archivos) |

---

## 4. Protocolo SDD de 8 puntos

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | `Tamano` sigue `@dataclass(frozen=True)` tras agregar `formato: str = "jpg"` — inmutabilidad y comparación por valor intactas (confirmado por `architect` y `design-patterns`, independientemente). |
| P2 | **DEFECTO → CORREGIDO** | `_ejecutar_grupo()` no limpiaba `dir_grupo` (symlinks + sidecars + fotos ya renderizadas) si fallaba la preparación del grupo o el movido final — la limpieza vivía fuera del alcance de cualquier `try/finally`. Ver §5. El resto de P2 (contrato tupla `(Path, bool, str)` en vez de `Result[T,E]`) es DIVERGENCIA JUSTIFICADA, confirmada independientemente por `code-reviewer` y `design-patterns`: es un contrato preexistente (no introducido por G-03/G-04), y el motivo técnico real ya documentado en el código (`_foto_exportada = Signal(bool, str)`: PySide6 no marshalea tipos custom entre hilos) sigue aplicando. |
| P3 | CONFORME | `procesar_imagen()` mantiene sus 2 call-sites externos (`controller/motor_previews.py`, `view/app.py::_exportar_foto_actual`) sin cambios de firma; `formato="jpg"` (default) reproduce el comportamiento previo sin `--out-ext`, verificado por los tests de G-04 y por el smoke real. |
| P4 | CONFORME | `darktable_cli` sigue inyectado por parámetro explícito en toda la cadena nueva (`_ejecutar_grupo`, `_exportar_foto_actual`). Sin variables globales nuevas. |
| P5 | DIVERGENCIA JUSTIFICADA | `_exportar_foto_actual()` en `view/app.py` construye `Tamano` y llama a `procesar_imagen()` directo, mismo nivel de acoplamiento que `_procesar_lote()` ya tenía — no es una violación nueva, es el mismo patrón ya rastreado como DIF-04-04 (extraer el hilo hacia `controller/`, diferido desde AUDIT_11). |
| P6 | CONFORME | 102 tests cubren Success y Failure de `_ejecutar_grupo` (agrupamiento, formato no-jpg, fotos ya existentes, fallo parcial por foto, limpieza de temporales) y `_exportar_foto_actual` (sin selección, formato seleccionado, no pasa por `ejecutar_lote`). Hueco documentado y aceptado: ningún test unitario ejercita `ejecutar_lote → _ejecutar_grupo → subprocess.run` de punta a punta sin mockear `_ejecutar_grupo` — compensado con verificación manual contra el binario real, documentada en `SPRINT_08` (looks correctos por foto, sin contaminación cruzada). |
| P7 | DIVERGENCIA MENOR | Duplicación real de ~12 líneas de flags de `darktable-cli` entre `procesar_imagen()` y `_ejecutar_grupo()` (construyen comandos sobre unidades distintas — un archivo vs. una carpeta — lo que dificulta una extracción limpia). Diferida a backlog (bajo riesgo: son flags de infraestructura, no política de negocio). El bloque de aviso de dimensiones (5 líneas, sí era política de negocio real) y el `600` mágico repetido 3 veces sí se corrigieron en este gate — ver §5. |
| P8 | CONFORME | El agrupamiento `dict + setdefault` en `ejecutar_lote()` es idiomático (más simple y sin el riesgo de pre-ordenado de `itertools.groupby`); `_ejecutar_grupo` resuelve `look.xmp_para(entrada)` por foto individual, evitando contaminación cruzada incluso si dos `Look` distintos compartieran `slug`. Sin patrones GoF forzados donde 2 variantes no lo ameritan (Template Method evaluado y descartado explícitamente por los agentes `architect` y `design-patterns`, de forma independiente). |

### Resumen

| Clasificación | Cantidad |
|---------------|:--------:|
| CONFORME | 5 |
| DIVERGENCIA JUSTIFICADA | 2 |
| DIVERGENCIA MENOR | 1 |
| DEFECTO (sin resolver) | **0** |

**Tasa de paso**: (5 + 2) / 8 = **87.5%** (meta ≥ 85%) ✅
1 DEFECTO detectado durante el gate, corregido con TDD antes de emitir el veredicto.

---

## 5. DEFECTO encontrado y corregido (fase Act)

### DEFECTO — `_ejecutar_grupo()` no limpiaba `dir_grupo` en todos los caminos de excepción

**Encontrado por**: sub-agente `security-auditor`, confirmado leyendo el código
directamente (líneas 305 y 369 de la versión pre-fix) antes de aceptar el
hallazgo.

`dir_grupo` (el directorio temporal con los symlinks de entrada, los sidecars
XMP y las fotos ya renderizadas) se creaba al inicio de la función pero solo
se limpiaba (`shutil.rmtree`) en la última línea, **fuera de todo
try/finally**. Dos rutas de excepción reales lo dejaban huérfano:

1. El loop de preparación (symlinks + escritura de sidecars): si
   `xmp_origen.read_bytes()` lanzaba `FileNotFoundError`, o `symlink_to()`
   fallaba (disco lleno, permisos), la excepción salía de la función antes de
   llegar a cualquier limpieza.
2. El loop final de `shutil.move()`: un fallo ahí (permisos, disco lleno,
   filesystems distintos) dejaba el directorio completo sin limpiar,
   **incluidas fotos personales ya renderizadas**.

**Impacto real**: fuga de espacio en disco y persistencia no controlada de
copias de fotos del usuario en el directorio temporal del sistema — no es una
exposición a terceros (el temporal tiene permisos `0700`, confirmado
empíricamente), pero sí una falla de higiene de datos que un uso prolongado
de la app (muchos lotes, algún fallo ocasional de disco/permisos) iría
acumulando en silencio.

**Reproducido con 2 tests RED** antes de corregir:
- `test_ejecutar_grupo_limpia_directorio_temporal_si_falla_antes_de_invocar_darktable`: XMP de origen inexistente → `FileNotFoundError` antes de invocar darktable-cli.
- `test_ejecutar_grupo_limpia_directorio_temporal_si_falla_el_movido_final`: `shutil.move` mockeado para fallar con `OSError`.

Ambos confirmaron el defecto (directorio huérfano verificable en
`tempfile.gettempdir()`) antes del fix.

**Fix**: se envolvió toda la preparación + invocación + movido en un único
`try/finally` sobre `dir_grupo`, de modo que `shutil.rmtree(dir_grupo,
ignore_errors=True)` corre sin importar cómo termine la función (retorno
normal o cualquier excepción).

**De paso** (hallazgos de bajo costo convergentes en `code-reviewer`,
`architect` y `refactor-planner`, de forma independiente):
- `_mensaje_con_aviso()` nuevo: deduplica el bloque de aviso de dimensiones
  (5 líneas idénticas en `procesar_imagen` y `_ejecutar_grupo`).
- `TIMEOUT_POR_FOTO_SEGUNDOS = 600` nuevo: reemplaza el `600` literal
  repetido 3 veces (incluido un recálculo redundante en el mensaje de
  timeout de `_ejecutar_grupo`).

- **Tests**: los 2 mencionados arriba, en `tests/test_orquestador.py`.
- **Commit**: `299abbb`
- **Verificación real post-fix**: re-ejecutado el spike de correctitud contra
  `darktable-cli` real (3 fotos, 2 looks) — mismo resultado que antes del fix
  (`ok=3 errores=0`, looks correctos por foto) — y confirmado que ni el
  camino de éxito ni los de excepción forzada dejan directorios
  `dt_zeroclick_grupo_*` huérfanos en el temporal del sistema.

---

## 6. Reportes de los sub-agentes (con verificación del auditor)

Los 5 reportes se contrastaron contra el código antes de incorporarse.

| Sub-agente | Hallazgo principal | Verificación |
|---|---|---|
| `security-auditor` | Sin inyección de shell (comando siempre `list[str]`, nunca `shell=True`); `Tamano.formato` sin whitelist no es explotable (`Path.with_suffix()` rechaza separadores con `ValueError`, confirmado ejecutándolo); symlinks con nombre derivado de `.stem` no permiten traversal; **DEFECTO real de limpieza de `dir_grupo`** | Confirmado leyendo el código y reproduciendo el defecto con 2 tests RED antes de corregir |
| `code-reviewer` | Manejo de timeout en `_ejecutar_grupo` es CONFORME (sin estado inconsistente); duplicación real pero acotada (12 líneas de flags + 5 de aviso); agrupamiento por `slug` es seguro porque `xmp_para(entrada)` se resuelve por foto, no por grupo; hueco de cobertura en el camino completo `ejecutar_lote→_ejecutar_grupo→subprocess` (mitigado con verificación manual documentada) | Confirmado — el hallazgo de duplicación coincide con `architect` y `refactor-planner` de forma independiente, lo que subió su prioridad de corrección |
| `architect` | `_ejecutar_grupo` en `model/` es consistente con que `procesar_imagen` ya manejaba `subprocess`/`tempfile`; sin dependencias nuevas de `model/` hacia `view/`/`controller/`; acoplamiento UI→modelo en `_exportar_foto_actual` es igual al de `_procesar_lote`, no una regresión nueva | Confirmado con `grep -rn "PySide6\|from view\|from controller" src/model/` (sin resultados) |
| `refactor-planner` | Ningún hallazgo alcanza DEFECTO; recomienda corregir ahora el bloque de aviso duplicado y el timeout mágico (bajo costo); duplicación de flags y el largo de `_ejecutar_grupo` quedan diferidos por proporcionalidad | Ambas correcciones "ahora" se aplicaron en el mismo commit que el DEFECTO |
| `design-patterns` | Ausencia de `Result[T,E]` es deliberada y consistente (el propio `_ejecutar_grupo` lo documenta en su docstring); Template Method/Strategy evaluado y descartado (2 variantes no lo justifican); agrupamiento con `dict+setdefault` es más idiomático que `itertools.groupby` aquí (evita el pre-ordenado obligatorio) | Confirmado — coincide con la conclusión independiente de `code-reviewer` sobre Result[T,E] |

**Seguridad — resultado neto**: sin inyección de shell, sin path traversal
explotable, sin PII expuesta a terceros (logs viven fuera del repo, en
`~/Library/Logs/ZeroClick/`). Único DEFECTO real fue de higiene de
temporales (§5), ya corregido.

---

## 7. Hallazgos diferidos (backlog para el próximo Planning)

| ID | Hallazgo | Origen |
|----|----------|--------|
| DIF-04-09 | Extraer `_flags_comunes(tamano, configdir)` para eliminar la duplicación de ~12 líneas de flags de darktable-cli entre `procesar_imagen()` y `_ejecutar_grupo()` | AUDIT_12 / `code-reviewer`, `architect`, `refactor-planner` (convergente) |
| DIF-04-10 | Validar `Tamano.formato` contra una whitelist en `__post_init__` (hoy no explotable, pero falla tarde y sin mensaje claro si se invoca con un valor inválido fuera de la UI) | AUDIT_12 / `security-auditor` |
| DIF-04-11 | `_exportar_foto_actual()` no captura excepciones dentro de `tarea()`: si `procesar_imagen` lanza, el hilo muere en silencio y el botón queda deshabilitado sin aviso. Mismo patrón preexistente que `_procesar_lote()` (DIF-04-04) — no es una regresión nueva, pero ambos comparten la misma deuda | AUDIT_12 / `code-reviewer` |

Los ya existentes (DIF-04-04 a DIF-04-08, de AUDIT_11) siguen vigentes sin
cambios — este gate no los resuelve ni los agrava.

---

## 8. Veredicto

**APROBADO** — tasa SDD 87.5% (≥ 85%), 0 DEFECTOS sin resolver.

El defecto encontrado se corrigió dentro de este mismo gate con TDD
(RED → fix → GREEN), con test de regresión, y se verificó end-to-end contra
`darktable-cli` real tras el fix.

**Este gate cierra la Fase G.** Los 6 SPECs del Sprint 08 (G-01, G-02, G-03,
G-04, G-05, G-06) están implementados, verificados contra el binario real, y
auditados con el protocolo de 8 puntos (G-01/G-05/G-06 en AUDIT_11, G-02/G-03/
G-04 aquí). Sprint 08 pasa a COMPLETADO.

**Recomendación de proceso** (fuera del veredicto, dirigida al siguiente
ciclo): de los 5 hallazgos de duplicación/código reportados por los
sub-agentes, 3 convergieron de forma independiente en los mismos dos puntos
exactos (aviso de dimensiones, timeout mágico) — esa convergencia entre
agentes con prompts y enfoques distintos es una señal más confiable de que
vale la pena corregir ahora que el juicio de un solo agente. Vale la pena
seguir usando esa convergencia como criterio de priorización en gates
futuros, en vez de tratar cada hallazgo de forma aislada.

# Planning 05 — Empaquetado, identidad de la app y UI que respeta la pantalla

**Fecha**: 2026-07-20
**Origen**: Solicitud directa del usuario tras el cierre de la Fase G (Sprint 08),
más el backlog de hallazgos diferidos acumulado en Planning 04 (DIF-04-04 a
DIF-04-11).
**Objetivo**: Pulir el producto para uso real en una portátil de 13": (1) que la
app tenga **nombre propio visible** ("Darktable Zero Click", no "EdicionFotos"),
(2) un **icono simple**, (3) que la **ventana nunca se salga de la pantalla** y
(4) que las **imágenes de preview escalen de forma proporcional** al redimensionar,
sin forzar un tamaño fijo que desborde. Además, absorber del backlog de AUDIT_11/
AUDIT_12 los hallazgos de robustez que impactan al usuario final del `.app`.
**Metodología**: SDD / CDAID v2, protocolo completo. Antes de proponer alcance se
ejecutó un **spike de medición real** contra el layout de la app (ver §Investigación).

---

## Investigación técnica previa (spike ejecutado contra la app real)

Medido con la propia `ZeroClickApp`, no por lectura de código:

| Pregunta | Método | Resultado |
|---|---|---|
| ¿De dónde sale "EdicionFotos" en la barra superior? | Grep de `setWindowTitle`/`setApplicationDisplayName`/`CFBundleName` | El título de ventana es `"Zero-Click"` (`app.py:25`); **no existe** `QApplication.setApplicationDisplayName()`. En modo dev (`python3 -m src`), macOS usa el nombre del **proceso/carpeta** (`EdicionFotos`) para el menú superior. En el `.app` empaquetado mostraría `ZeroClick` (del `--name`). Ninguno de los dos es "Darktable Zero Click". |
| ¿Por qué se sale de la pantalla al seleccionar una foto? | `TAMANO_PANEL` + escalado real de una foto vertical | `TAMANO_PANEL = 720` (`visor.py:14`) fija cada panel a 720px por lado. Una foto vertical típica (2268×4032, formato PureShot/Insta360) escala a **405×720**: la altura de 720px, sumada a título + label de estado + barra + márgenes, **supera los ~800px útiles de un 13"**. Con fotos apaisadas el problema es el ancho (dos paneles → hasta 1440px). Nada acota la ventana a la pantalla. |
| ¿La API de geometría de pantalla sirve para acotar? | `QGuiApplication.primaryScreen().availableGeometry()` | Sí, la API funciona. **Salvedad crítica**: el backend `offscreen` (el que usan los tests en CI) reporta una pantalla *falsa* de 800×800 y **no propaga size hints** (`"This plugin does not support propagateSizeHints()"`). Por tanto, la corrección de tamaño **se debe verificar visualmente en la máquina real de 13"**, no solo en tests — igual que la disciplina ya establecida para darktable-cli. |
| ¿Existe algún icono en el repo? | `find` de `.icns/.ico/*icon*` | **No.** `icon=None` en `config/ZeroClick.spec:48`; `build_app.py` no pasa `--icon`. Hay que crear el asset desde cero. |

**Causa raíz del desborde** (para el SPEC H-03/H-04): el tamaño de las imágenes es
un valor **fijo e independiente de la pantalla y de la ventana** (`720`), duplicado
por los dos paneles lado a lado, y sin ningún tope que ligue la ventana a
`availableGeometry`. No es un bug de un widget puntual: es una decisión de layout.

---

## Decisiones Arquitectónicas

| # | Decisión | Razón | Alternativa descartada |
|---|----------|-------|------------------------|
| D1 | **Nombre canónico "Darktable Zero Click"** expuesto como *display name*, manteniendo el bundle/ejecutable como `ZeroClick` (sin espacios en el nombre de archivo). Se fija con `QApplication.setApplicationDisplayName("Darktable Zero Click")` + `setApplicationName` + `setWindowTitle` + `CFBundleDisplayName`/`CFBundleName` en el `.spec`. **Capitalización elegida por el usuario** (2026-07-20): es un nombre de producto, deliberadamente capitalizado — no confundir con las referencias en minúscula a `darktable`/`darktable-cli` (el binario externo), que se mantienen tal cual | `setApplicationDisplayName` es lo que corrige el "EdicionFotos" del menú superior en **modo dev**, no solo en el `.app`. Mantener el archivo `.app` sin espacios evita problemas de rutas/scripts | Renombrar el bundle a `"Darktable Zero Click.app"` — nombre de archivo con espacios, frágil en scripts de build/firma |
| D2 | **Icono simple generado desde un PNG maestro versionado** (`src/assets/icon/zeroclick.png`, 1024×1024), convertido a `.icns` en el paso de build con `iconutil`/`sips` (nativos de macOS, sin dependencia nueva). Se cablea en `.spec` (`icon=`), en `build_app.py` (`--icon`) y en runtime (`QApplication.setWindowIcon`) | Un solo PNG maestro es la fuente de verdad; el `.icns` es un artefacto derivado (no se versiona, se regenera). `setWindowIcon` da icono también en modo dev y en el dock | Diseñar el `.icns` a mano en un editor externo — no reproducible, no versionable como texto/fuente |
| D3 | **Previews responsivos**: cada panel guarda su `QPixmap` a resolución de origen y se **reescala en `resizeEvent`** al tamaño actual del label (`KeepAspectRatio`), con un mínimo por panel. El label usa `SizePolicy.Ignored` para **no** empujar el tamaño de la ventana | Corrige la causa raíz: el tamaño de imagen deja de ser fijo y pasa a seguir a la ventana. Guardar el pixmap de origen evita degradación por reescalados sucesivos (nunca se escala desde una versión ya reducida) | `setScaledContents(True)` — deforma la imagen (ignora aspect ratio); escalar desde el pixmap ya reducido — pérdida acumulada de calidad |
| D4 | **Ventana acotada a la pantalla al arrancar**: tamaño inicial = `min(deseado, availableGeometry * 0.9)`, **centrada**, con `setMinimumSize` a un piso usable que quepa en 11"–13" (objetivo: ≤ 1000×640). Nunca abrir fuera de `availableGeometry` | Es la garantía dura de "no se sale de la pantalla", independiente de qué foto se cargue (porque D3 ya evita que la imagen empuje la ventana) | `showMaximized()` — no respeta la preferencia de tamaño del usuario y tapa toda la pantalla; `setFixedSize` — impide que el usuario agrande la ventana en pantallas grandes |
| D5 | **Robustez de E/S del backlog surface-first**: los fallos al crear directorios (logs, carpeta de salida) y las rutas de `QSettings` inválidas se capturan y se comunican con `QMessageBox` (UI) o mensaje guiado (CLI), no suben como traza silenciosa | Son fallos esperables en el `.app` distribuido (permisos, disco lleno, carpeta borrada entre sesiones); el usuario final debe enterarse, no que el hilo muera en silencio | Dejarlos como están — aceptable en un script personal, no en un `.app` que se comparte |

---

## Alcance (Fase H)

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Riesgo |
|----|----------|-------------------|:--------:|:------:|
| H-01 | **Identidad: nombre "Darktable Zero Click" en toda la barra superior** — **`[x]` hecho, 2026-07-20** — **defecto de empaquetado corregido 2026-07-21, ver H-02** | `iniciar_app()` fija `QApplication.setApplicationName("Darktable Zero Click")` + `setApplicationDisplayName(...)`; `ZeroClickApp.__init__` cambia `setWindowTitle("Zero-Click")` → `"Darktable Zero Click"`; el `.spec` añade `CFBundleName`/`CFBundleDisplayName` vía `info_plist` en `BUNDLE(...)`. **Actualizar los 2 asserts existentes** del título viejo: `tests/test_ui_selector.py:21` y `tests/test_main.py:23` (ambos `windowTitle() == "Zero-Click"`). **Defecto real encontrado durante H-02** (2026-07-21): el `.spec` **no es la fuente de verdad del build** (`build_app.py` invoca PyInstaller con flags CLI, que regenera su propio spec e ignora `config/ZeroClick.spec` — ya documentado en `README.md` §6.10, pasado por alto al implementar H-01). El modo dev (título, dock, menú) sí quedó bien con `setApplicationDisplayName`; lo que **no** llegaba al `.app` real empaquetado era `CFBundleDisplayName`, porque PyInstaller CLI no tiene flag para esa clave. Corregido post-procesando el `Info.plist` generado con `plistlib` en `build_app.py` (ver H-02) | Bajo | Bajo |
| H-02 | **Icono simple de la app** — **`[x]` hecho, 2026-07-21** (verificado visualmente en el Dock, Mac de 13" real) | `src/assets/icon/generar_icono.py` dibuja el icono en código (QPainter, reproducible) — se mostraron 2 variantes al usuario en un artifact de comparación y eligió **"Teal Orange"** (anillo partido teal/naranja, referencia al look propio del proyecto; la variante descartada, "Apertura", anillo teal monocromo, queda documentada aquí, no en código). PNG maestro versionado en `src/assets/icon/zeroclick.png`. `build_app.py::generar_icns()` convierte a `.icns` con `sips`+`iconutil` (`sistema` inyectable para tests; `None` fuera de macOS, sin fallar el build); se pasa como `--icon` a PyInstaller. Runtime: `QApplication.setWindowIcon(QIcon(png))` en `view/main.py`. **Hallazgo real durante la implementación** (ver también corrección de H-01 abajo): `CFBundleDisplayName` no tiene flag CLI en PyInstaller — se post-procesa el `Info.plist` del `.app` ya generado con `plistlib` (`build_app.py::_actualizar_info_plist()`) | Medio | Bajo (toolchain macOS-only; Windows ya diferido) |
| H-03 | **La ventana nunca se sale de la pantalla** — **`[x]` hecho, 2026-07-21** (verificado visualmente en la Mac de 13" real) | `_tamano_acotado()` (función pura en `view/app.py`) calcula `min(deseado, 0.9*disponible)`; `_ajustar_tamano_a_pantalla()` la usa con `QGuiApplication.primaryScreen().availableGeometry()`, centra con `frameGeometry().moveCenter(...)`, y `setMinimumSize(1000, 640)` como piso. Reemplaza el `resize(1000, 700)` fijo de antes. **Verificado real**: la ventana abrió en `1296×768` (vs. los `1000×700` fijos de antes), centrada, sin tocar bordes — y de paso le da bastante más aire a los paneles del visor (mejora directa sobre DIF-05-02, aunque esa sigue abierta para revisión más profunda) | Medio | Medio (comportamiento dependiente de pantalla; requiere prueba en máquina real, no solo CI) |
| H-04 | **Imágenes de preview proporcionales al redimensionar** — **`[x]` hecho (criterio de la SPEC), 2026-07-20** — **tamaño percibido queda como DIF-05-02, ver abajo** | `_LabelEscalable` (nueva clase en `view/visor.py`) guarda el pixmap de origen y reescala en `resizeEvent` con `KeepAspectRatio`; `SizePolicy.Ignored` + `TAMANO_MINIMO_PANEL=200` como piso (reemplaza `TAMANO_PANEL=720` fijo). **2 hallazgos reales solo visibles al verificar en pantalla real** (no los cubrían los tests iniciales, offscreen no los detecta): (1) el contenedor `columna` de cada panel se quedaba `Preferred` y no reclamaba el espacio sobrante ante el layout padre — corregido con `Expanding`, con test de regresión que reproduce el bug (crecía el ancho pero no el alto); (2) proporción visor:controles subida de 1:2 a 1:3 para darle más ancho al visor. **Con ambos fixes aplicados, la imagen visible sigue siendo más chica que con el comportamiento viejo** (ver DIF-05-02) — el criterio de la SPEC (escala proporcionalmente, sin deformar, sin desbordar, sin empujar la ventana) está cumplido y probado; el criterio *no escrito pero real* de "se ve tan grande o más grande que antes" no se cumple todavía | Medio | Medio (cuidar recursión de `resizeEvent`/thrash de layout; escalar siempre desde el pixmap de origen) |
| H-05 | **Robustez de E/S y validación (backlog de AUDIT_11/12)** — **`[x]` hecho, 2026-07-21** | Absorbe **DIF-04-07** (`configurar_logging()` degrada a solo-consola si falla el `mkdir` del directorio de logs, en vez de tumbar la app antes de mostrar la UI; `_crear_carpeta_salida()` en `view/app.py` captura `OSError` del `mkdir` de la carpeta de salida y avisa con `QMessageBox.critical` en vez de que la excepción salga sin mensaje del slot de Qt), **DIF-04-08** (la carpeta restaurada de `QSettings` se valida con `is_dir()` + `os.access(W_OK)`; si ya no es válida se ignora con un `logger.warning`, no se hereda rota), **DIF-04-10** (`Tamano.formato` validado contra `FORMATOS_VALIDOS` en `__post_init__`), **DIF-04-11** (nueva señal `_error_inesperado`: `tarea()` en los hilos de `_procesar_lote()` y `_exportar_foto_actual()` captura cualquier excepción no prevista y avisa en vez de morir en silencio con el botón deshabilitado para siempre — sin mover el hilo de capa, esa extracción sigue diferida como DIF-04-04) | Medio | Bajo |
| H-06 | **Cierres baratos del backlog** (opcional dentro de la fase) — **`[x]` hecho, 2026-07-21** | **DIF-04-09**: `_flags_comunes(tamano, configdir)` deduplica las ~12 líneas de flags de darktable-cli compartidas por `procesar_imagen()` y `_ejecutar_grupo()` (recomendado convergentemente por 3 auditores en AUDIT_12); comportamiento sin cambios, confirmado con la suite existente (131 tests, sin tocar las aserciones de `comando[0..3]` ni el orden de flags). **DIF-04-06**: `_conectar_marca_de_cierre()` registra `"--- sesion cerrada ---"` vía `aboutToQuit`, simétrico a la marca de arranque (AUDIT_11) — decisión tomada: sí se quiere la marca (permite distinguir en el log un cierre normal de un crash, sin frontera visible antes). **Verificado real**: cerrado con Cmd+Q en la Mac de 13", ambas marcas quedaron en `~/Library/Logs/ZeroClick/zeroclick.log` | Bajo | Bajo |

**Fuera de alcance (se re-difieren, con razón):** **DIF-04-04** (extraer el
`threading.Thread` de `view/` a `controller/`) y **DIF-04-05** (extraer el CLI de
`model/orquestador.py`). Son refactors arquitectónicos que tocan mucho código
recién auditado y estable; hacerlos justo tras cerrar un gate limpio arriesga
desestabilizar sin necesidad funcional inmediata. Van a un **sprint de refactor
dedicado** cuando haya apetito, no mezclados con features de UX. (H-05 sí toca el
manejo de excepción del hilo —DIF-04-11— porque es robustez visible al usuario,
pero **sin** mover el hilo de capa.)

---

## Análisis de Riesgos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| El `offscreen` de CI reporta una pantalla falsa (800×800) y no propaga size hints | Los tests de H-03/H-04 pueden pasar en verde sin que la ventana realmente quepa en un 13" | H-03/H-04 exigen **verificación visual en la máquina real** antes de cerrar el gate (documentado en el SPEC). Los tests automatizados cubren la *lógica* (se llamó a `availableGeometry`, el pixmap se reescaló al tamaño del label), no el resultado visual final |
| `resizeEvent` que reescala puede entrar en bucle o thrashear el layout | UI que parpadea o se cuelga al arrastrar el borde de la ventana | Escalar el pixmap **dentro** del label sin cambiar su `sizeHint` (labels con `SizePolicy.Ignored`); escalar siempre desde `_pixmap_original`, nunca desde el ya mostrado; probar arrastrando el borde en la máquina real |
| Cambiar el título/nombre rompe un test que asserte "Zero-Click" | Gate rojo por un assert desactualizado | **Confirmado en el spike**: son exactamente 2 (`test_ui_selector.py:21`, `test_main.py:23`); se actualizan dentro de H-01. No hay otros usos del título como string literal en `tests/` |
| El icono generado con `iconutil` no está disponible fuera de macOS | `build_app.py` falla en un entorno no-mac | Guardar la conversión a `.icns` tras un chequeo de plataforma; en no-macOS, seguir sin icono (Windows ya está diferido, no bloquea) |
| El nombre "Darktable Zero Click" puede leerse como que es software oficial de darktable | Confusión de marca | Es un cliente/wrapper de `darktable-cli`, no darktable; el nombre lo describe fielmente. Si se quisiera diferenciar más, es un cambio de una constante. No bloquea |

---

## Hallazgos Diferidos (backlog vivo tras esta fase)

| ID | Hallazgo | Estado |
|----|----------|--------|
| DIF-04-04 | Extraer el `threading.Thread` de `view/app.py` hacia `controller/` (SRP MVC) | **Re-diferido** a un sprint de refactor dedicado (ver "Fuera de alcance") |
| DIF-04-05 | Extraer el CLI (`cmd_*`, `main()`) fuera de `model/orquestador.py` | **Re-diferido** al mismo sprint de refactor |
| DIF-04-01 | Acelerar el preview interactivo de una sola foto por debajo del piso de ~6.5s | Sigue diferido (spike propio, mayor incertidumbre) |
| DIF-04-02 | Formatos de exportación adicionales (EXR, J2K, PPM/PFM) | Sigue diferido (trivial si se pide) |
| DIF-04-03 | Enviar logs a un servicio externo | Descartado por filosofía de un solo autor |
| DIF-05-01 | Visor con zoom/pan (`QGraphicsView`+`QGraphicsPixmapItem` u otro widget más capaz) para inspeccionar detalle de los paneles Original/Editada — pedido del usuario tras verificación visual real de H-04 en el 13": incluso ya corregido el bug de layout (Expanding) y ajustada la proporción visor:controles a 1:3, los paneles siguen siendo chicos para juzgar nitidez/detalle | Diferido a un sprint futuro (decisión del usuario, 2026-07-20): es una feature nueva real (zoom, pan, ajustar-a-ventana vs 1:1, quizás expandir un panel a pantalla completa), no una corrección de H-04 — merece su propio SPEC/Planning |
| DIF-05-02 | **Regresión de tamaño percibido**: con `TAMANO_PANEL=720` fijo (el comportamiento viejo, buggy pero "grande"), la imagen siempre ocupaba hasta 720×720px sin importar la ventana. Con el fix de H-04 (tamaño real = espacio real del layout), en la ventana por defecto (`1000×700`, sin H-03 todavía) el espacio real por panel — descontando título, `lbl_estado`, barra de progreso, títulos "Original"/"Editada", el panel de controles (1/4 del ancho) y los **dos paneles lado a lado** — es **menor** a 720px. Verificado por el usuario en la Mac de 13" real (2026-07-20): "no ha habido un cambio sustancial... sigue pequeña a comparación de antes". No es un defecto de la lógica de escalado (esa parte está probada y correcta) — es que la ventana actual no le da suficiente espacio real a dos paneles cómodos | **Diferido, con ajuste pendiente explícito** (decisión del usuario, 2026-07-20): se retoma con más profundidad después de H-03. Dos palancas ya identificadas para cuando se retome: (1) H-03 dará una ventana bastante más grande por defecto (`availableGeometry` de un 13" ≈ 1280×800pt vs los `1000×700` fijos actuales), lo que por sí solo puede aportar espacio real sin tocar más layout; (2) si no alcanza, reconsiderar apilar Original/Editada en vertical en vez de lado a lado — las fotos objetivo del proyecto son verticales (9:16, Instagram/TikTok), así que "lado a lado" reparte el ancho entre 2 cuando el cuello de botella real para una foto vertical es el ANCHO, no el alto. Conectado con DIF-05-01 (el visor con zoom/pan sería la solución de fondo, pero es una feature aparte, no un ajuste de layout) |

| DIF-05-03 | `_crear_carpeta_salida() -> bool` (`view/app.py`) mezcla captura de `OSError` con presentación de `QMessageBox`, inconsistente con el precedente `Result[T,E]` de `detectar_darktable()` — no es un defecto funcional (ambos call-sites cubiertos por test), es una divergencia de vocabulario de diseño | AUDIT_13 / `design-patterns`. Un `Result[None, OSError]` + helper compartido de presentación preservaría DRY y la convención |
| DIF-05-04 | `FORMATOS_VALIDOS` (`model/orquestador.py`) duplica de facto la tripleta ya hardcodeada en `combo_formato` de `view/app.py` — hoy en sync, pero "un hecho, dos lugares"; si se agrega un formato nuevo hay que recordar tocar ambos | AUDIT_13 / `refactor-planner`. Bajo riesgo, no urgente |

Los DIF-04-06 a 04-11 se **absorben** en esta fase (H-05/H-06) y salen del backlog.

---

## Esfuerzo Total

| SPEC | Tamaño | Notas |
|------|--------|-------|
| H-01 identidad/nombre | 1 SPEC pequeño | Cambios de constantes + `.spec` |
| H-02 icono | 1 SPEC medio | Requiere crear el asset (parte de diseño) |
| H-03 ventana acotada | 1 SPEC medio | Verificación real obligatoria |
| H-04 previews responsivos | 1 SPEC medio | El más delicado técnicamente (`resizeEvent`) |
| H-05 robustez de E/S | 1 SPEC medio | 4 hallazgos del backlog agrupados |
| H-06 cierres baratos | 1 SPEC pequeño (opcional) | Refactor + log de cierre |

**Estimado**: 1 sprint (Sprint 09). H-01/H-02/H-03/H-04 son el núcleo (lo que el
usuario pidió); H-05 es valor de robustez alto/bajo costo; H-06 es opcional.

---

## Orden de ejecución recomendado (evaluación estratégica)

1. **H-01 (nombre)** primero — es de una línea por sitio, cero riesgo, y da resultado
   visible de inmediato (el "EdicionFotos" desaparece). Buen arranque.
2. **H-04 (previews responsivos)** antes que **H-03 (ventana acotada)** — es la *causa
   raíz* del desborde. Si las imágenes ya no empujan la ventana, H-03 se vuelve una
   simple garantía de arranque, no una pelea contra un layout que crece solo. Hacerlo
   al revés arriesga "resolver" el tamaño de ventana y que la primera foto lo rompa.
3. **H-03 (ventana acotada)** — cierra el problema de "se sale de la pantalla" con la
   red de seguridad de arranque, ya sobre un layout que se comporta. **Verificar en el
   13" real** (arrastrar bordes, cargar foto vertical y apaisada, ver que nada se corta).
4. **H-02 (icono)** — independiente del resto; se puede intercalar. Requiere una micro-
   decisión de diseño (concepto del icono) que conviene mostrar al usuario al implementar.
5. **H-05 (robustez)** — valor alto para el `.app` distribuido, sin tocar features; va
   después del núcleo de UX porque no es lo que duele hoy, pero sí antes de distribuir.
6. **H-06 (cierres baratos)** — opcional; si queda tiempo/apetito en el sprint. El
   `_flags_comunes` (DIF-04-09) ya lo pidieron 3 auditores, así que tiene respaldo.

**Regla de verificación de la fase** (heredada de la disciplina del proyecto): H-03 y
H-04 **no se dan por cerrados sin captura de pantalla en la máquina de 13" real** —
el `offscreen` de CI miente sobre el tamaño de pantalla. Los tests automatizados
validan la lógica; el ojo valida el resultado.

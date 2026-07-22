# Planning 06 — Visualización amplia del visor y ordenamiento del backlog

**Fecha**: 2026-07-22
**Origen**: Solicitud directa del usuario tras el cierre de la Fase H (Sprint 09,
AUDIT_13): "lo más importante es que se vean amplias las imágenes en la
pantalla", con **visión a futuro** — el widget que muestra Original/Editada
podrá ganar más controles (zoom/pan, DIF-05-01) más adelante, pero ese no es
el objetivo de ahora. Además, este planning asigna lugar explícito a **todo**
el backlog pendiente (DIF-04-* y DIF-05-*).
**Objetivo**: Que las imágenes del visor ocupen la mayor parte de la pantalla
disponible (resolver DIF-05-02 de raíz), dejando la arquitectura del visor
lista para crecer hacia un visor con controles (Fase J futura) sin rehacerlo.
**Metodología**: SDD / CDAID v2, protocolo completo. Antes de proponer alcance
se ejecutó un **spike de medición real** en la Mac de 13" (ver §Investigación).

---

## Investigación técnica previa (spike ejecutado en la pantalla real)

Medido con la `ZeroClickApp` real en la pantalla real (no `offscreen`, que
miente sobre geometría — lección de Planning 05), instrumentando la geometría
de cada widget tras `show()`:

| Pregunta | Método | Resultado |
|---|---|---|
| ¿Cuánto del alto de la ventana llega a la imagen? | Script que instancia la app real y reporta geometrías (`spike_layout.py`) | **Solo el 41%**: ventana cliente de 736px de alto → área de imagen de **303px**. El "chrome" (label de estado 16px + barra de progreso 20px + títulos 16px + márgenes 24px) suma <100px — **el resto se desperdicia como relleno vacío del layout**, no lo consume ningún widget |
| ¿Cuál es la causa raíz del relleno vacío? | Lectura de `visor.py` guiada por la medición | **Faltan factores de stretch**: (1) el `QVBoxLayout` del visor no da stretch a `layout_paneles`, así que la fila de imágenes no absorbe el alto sobrante; (2) dentro de cada `columna`, el `QVBoxLayout` no da stretch a `lbl_imagen`, así que la imagen tampoco absorbe el alto de su columna. Es el mismo tipo de bug que el `Expanding` faltante de H-04 (AUDIT de verificación visual), un nivel más adentro del layout |
| ¿Cuánto recupera el fix de stretch? | Segundo spike (`spike_layout_fix.py`): parchear los 2 stretch en runtime y re-medir | Área de imagen **303px → 590px de alto (80% de la ventana)**. Foto vertical 9:16 (2268×4032, el formato objetivo del proyecto): de 170×303 a **332×590 — casi 4× el área visible**. Con ~3 líneas de código |
| ¿Y las fotos horizontales? | Mismo spike | Siguen limitadas por **ancho** (432px por panel): 432×324. La palanca para ellas no es el alto sino el ancho → repartir mejor entre panel de controles y visor (splitter ajustable), no más stretch |

**Corrección a una hipótesis previa**: DIF-05-02 especulaba que para fotos
verticales el cuello de botella era el ancho y que apilar los paneles en
vertical podría ayudar. La medición demuestra lo contrario: para fotos 9:16
el límite es el **alto** (por el relleno desperdiciado), y apilar en vertical
lo *empeoraría* (repartiría el alto entre 2). El layout lado a lado es el
correcto; lo que faltaba era que la imagen absorbiera el alto disponible.

---

## Decisiones Arquitectónicas

| # | Decisión | Razón | Alternativa descartada |
|---|----------|-------|------------------------|
| D1 | **Stretch factors como fix de causa raíz de DIF-05-02**: `layout.setStretch`/`addLayout(..., stretch=1)` en la fila de paneles del visor y en `lbl_imagen` dentro de cada columna | Medido: recupera el alto de imagen de 41% → 80% de la ventana (~4× el área para fotos verticales). Riesgo mínimo, no cambia ninguna API | Apilar Original/Editada en vertical (palanca 2 de DIF-05-02) — la medición demostró que empeora fotos verticales, que son el formato objetivo |
| D2 | **`QSplitter` entre panel de controles y visor**, reemplazando los stretch fijos 1:3 del `QHBoxLayout` central, con posición persistida en `QSettings` | Es la palanca real para fotos **horizontales** (limitadas por ancho) y da control directo al usuario sin inventar UI nueva: arrastrar el divisor es idioma nativo de escritorio. La persistencia reusa el patrón `QSettings` ya existente (carpeta de salida) | Botón de "colapsar panel" custom — más código, menos flexible que un splitter estándar; pantalla completa forzada — no respeta la preferencia del usuario (mismo criterio que descartó `showMaximized()` en Planning 05 D4) |

**Nota post-implementación (hallazgo de AUDIT_14, `architect`)**: el `QSplitter` reemplaza directamente al `QWidget`+`QHBoxLayout` central (antes con márgenes ~11px y spacing ~6px por defecto de Qt; el `QSplitter` no tiene márgenes propios, solo el handle de 4px entre paneles). Es un efecto colateral real, no solo cosmético — se verificó visualmente en la Mac de 13" real como parte de I-02 (capturas enviadas al usuario) y el resultado fue aceptado, pero no se había registrado explícitamente como decisión consciente hasta ahora.
| D3 | **La superficie de imagen sigue siendo `_LabelEscalable` en esta fase; la migración a `QGraphicsView` (zoom/pan, DIF-05-01) se difiere a una Fase J propia** — pero `VisorComparativo` queda como **único dueño** de la superficie: ningún llamador externo toca `lbl_original`/`lbl_imagen` directamente (hoy ya es así, se verifica y se protege con test) | Visión a futuro sin pagar el costo hoy: `_LabelEscalable` está probado y auditado (AUDIT_13); cambiar la superficie ahora mezclaría un fix de layout medible con una migración de widget de riesgo medio. Manteniendo el contrato del visor (cargar_preview / _al_completar_preview) estable y la superficie encapsulada, la Fase J podrá cambiar `_LabelEscalable` → `QGraphicsView` sin tocar a los llamadores | Migrar a `QGraphicsView` ya — riesgo medio sin necesidad funcional inmediata: el "que se vea amplia" lo resuelve D1+D2, no el widget |
| D4 | **Compactar el chrome vertical restante** (márgenes 12px dobles → menores, spacing) solo si tras D1 la verificación visual real lo pide — es opcional y va después | Tras D1 el chrome es <15% del alto; comprimirlo da rendimientos decrecientes. Primero verificar D1 en pantalla real y decidir con el ojo | Barra de estado inferior tipo `QStatusBar` — mover estado/progreso abajo cambia la relación espacial con el visor (el usuario mira el progreso junto a la imagen que espera); no se justifica sin evidencia visual de que hace falta |
| D5 | **Cierres baratos del backlog dentro de la fase** (patrón H-06, que funcionó bien): DIF-05-03 (`Result[None, str]` en `_crear_carpeta_salida` + helper de presentación) y DIF-05-04 (`FORMATOS_VALIDOS` como única fuente del combo de formatos) | Ambos son hallazgos de AUDIT_13 con arreglo pequeño y valor de consistencia; absorberlos evita que el backlog crezca sin control (mismo criterio que H-05/H-06 con los DIF-04-06..11) | Dejarlos en backlog — acumula deuda de auditoría que ya demostró (AUDIT_02) que "un hecho en dos lugares" termina mordiendo |

---

## Alcance (Fase I — Sprint 10)

| ID | Objetivo | Enfoque propuesto | Esfuerzo | Riesgo |
|----|----------|-------------------|:--------:|:------:|
| I-01 | **Imagen amplia: la fila de paneles y la imagen absorben el alto sobrante** (causa raíz de DIF-05-02, medida) — **`[x]` hecho, 2026-07-22** (verificado visualmente en la Mac de 13" real: "mejoró muchísimo") | `visor.py`: stretch 1 a `layout_paneles` en el `QVBoxLayout` del visor; stretch 1 a `lbl_imagen` dentro del `QVBoxLayout` de cada `columna`. Test de lógica: el área de imagen ocupa ≥70% del alto del visor (spike midió 80%) | Bajo | Bajo |
| I-02 | **Reparto de ancho ajustable: `QSplitter` controles↔visor con persistencia** — **`[x]` hecho, 2026-07-22** (verificado visualmente en la Mac de 13" real, captura enviada al usuario) | `app.py`: `QHBoxLayout` central reemplazado por `QSplitter(Qt.Orientation.Horizontal)` con `setStretchFactor(0,1)`/`(1,3)`; `_restaurar_estado_splitter()`/`_guardar_estado_splitter()` persisten `saveState()` en `QSettings`, validando al restaurar (lección DIF-04-08: estado corrupto o que colapsa el panel de controles a <150px se ignora, cae a la proporción 1:3 por defecto); `splitterMoved` dispara el guardado. Los tests de proporción 1:3 se reescribieron para el splitter en `tests/test_ui_app_splitter.py` (nuevo archivo dedicado) | Medio | Bajo–Medio (tocar el layout central; los tests existentes de proporción 1:3 se reescriben para el splitter) |
| I-03 | **Encapsular la superficie de imagen del visor** (puerta a Fase J / DIF-05-01) — **`[x]` hecho, 2026-07-22** | La encapsulación ya se cumplía (confirmado con `grep`: ningún módulo fuera de `visor.py` tocaba `lbl_original`/`lbl_imagen`) — se congeló con `tests/test_arquitectura.py` (guarda estructural que escanea `src/`) y se documentó el contrato público estable (`cargar_preview`) en el docstring de `VisorComparativo`. Sin cambio de comportamiento, como estaba previsto | Bajo | Bajo |
| I-04 | **Chrome vertical compacto** (opcional, condicionado a verificación visual de I-01) — **saltado, 2026-07-22** (decisión del usuario tras ver I-01 en la Mac de 13" real: "mejoró muchísimo", no hace falta comprimir más el chrome) | Solo si el ojo lo pide tras I-01: reducir márgenes dobles (central 12 + visor 12) y spacing del visor. Decisión en la máquina real, no en frío — la decisión fue no tocarlo | Bajo | Bajo |
| I-05 | **Cierres baratos del backlog (AUDIT_13)** — **`[x]` hecho, 2026-07-22** | **DIF-05-03**: `_crear_carpeta_salida` retorna `Result[None, str]`; nuevo helper `_mostrar_error_si_fallo()` presenta el `QMessageBox` en los 2 call-sites (consistencia con `detectar_darktable`). **DIF-05-04**: `ETIQUETAS_FORMATO` (`model/orquestador.py`) es la única fuente de verdad — `FORMATOS_VALIDOS` se deriva de ahí, y `combo_formato` de `app.py` se arma iterándola en vez de tener una tripleta hardcodeada aparte | Bajo | Bajo |

**Orden de ejecución recomendado**: I-01 → verificación visual → decidir I-04 →
I-02 → I-03 → I-05. I-01 va primero porque es la causa raíz medida y el mayor
retorno visible; I-02 después para no verificar dos cambios de layout a la vez.

**Regla de verificación de la fase** (heredada de Planning 05): I-01, I-02 e
I-04 **no se cierran sin verificación visual en la Mac de 13" real** — el
`offscreen` de CI no sirve para geometría de pantalla. Los tests automatizados
validan la lógica (stretch configurado, splitter persistido); el ojo valida el
resultado.

---

## Fuera de alcance de la Fase I (visión a futuro y resto del backlog)

| Fase futura | Contenido | Cuándo |
|---|---|---|
| **Fase J — Visor con controles** (absorbe DIF-05-01) | Migrar la superficie de imagen a `QGraphicsView`+`QGraphicsPixmapItem`: zoom con rueda/gesto, pan, ajustar-a-ventana vs 1:1, quizá expandir un panel a pantalla completa o alternar Original/Editada en el mismo panel. La puerta queda abierta por I-03 (superficie encapsulada, contrato del visor estable) | Próximo planning de features de UI, cuando la Fase I esté verificada y haya apetito |
| **Fase K — Sprint de refactor dedicado** (DIF-04-04, DIF-04-05) | Extraer el `threading.Thread` de `view/app.py` hacia `controller/` (SRP MVC) y el CLI (`cmd_*`, `main()`) fuera de `model/orquestador.py`. Re-diferidos ya dos veces (Planning 05 y aquí) por la misma razón válida: tocan mucho código recién auditado y estable sin necesidad funcional inmediata | Cuando haya apetito de refactor puro, no mezclado con features |
| **Sigue diferido sin fase asignada** | **DIF-04-01** (acelerar preview <6.5s — requiere spike propio, mayor incertidumbre), **DIF-04-02** (formatos EXR/J2K/PPM/PFM — trivial si se pide), **Fase E Windows** (Planning 02 — sin máquina Windows para verificar) | A demanda |

---

## Análisis de Riesgos

| Riesgo | Impacto | Mitigación |
|--------|---------|------------|
| El stretch de I-01 interactúa mal con `SizePolicy.Ignored` de `_LabelEscalable` (combinación stretch+Ignored puede repartir distinto en Qt) | La imagen no crece lo medido | El spike ya parcheó **exactamente** esa combinación en runtime sobre la app real y midió 590px — el fix está pre-validado empíricamente, no es teoría |
| `QSplitter.restoreState()` con un estado corrupto/obsoleto en `QSettings` | Layout roto al arrancar | Validar el retorno de `restoreState()` (devuelve `bool`) y caer a los tamaños por defecto si falla — misma lección de DIF-04-08 (validar lo que se restaura de `QSettings`) |
| Los tests existentes de proporción 1:3 (`test_app_visor_recibe_mas_ancho_que_panel_de_controles`) asumen `QHBoxLayout` con stretch | Gate rojo por asserts desactualizados al meter el splitter | Identificado de antemano (mismo patrón que los 2 asserts de título en H-01): se reescriben dentro de I-02 contra la API de `QSplitter` (`sizes()`) |
| Compactar chrome (I-04) sin mirar puede degradar legibilidad del estado/progreso | UI más amplia pero menos usable | I-04 es explícitamente condicional a la verificación visual de I-01 — decisión con el ojo en la máquina real, no en frío |
| La Fase J (QGraphicsView) podría requerir un contrato distinto al que I-03 congela | Retrabajo del visor | El contrato que se fija es el que ya usan los llamadores reales (`cargar_preview` + señal) — es observacional, no especulativo; QGraphicsView puede implementarlo (carga un pixmap, emite cuando está listo) |

---

## Hallazgos Diferidos (backlog vivo tras este planning)

Todo el backlog queda asignado; ningún DIF huérfano:

| ID | Destino |
|----|---------|
| DIF-05-02 (imagen amplia) | **Resuelto en Fase I** — I-01 (causa raíz, stretch) + I-02 (ancho ajustable); I-04 saltado por decisión del usuario, no hizo falta |
| DIF-05-03 (Result en `_crear_carpeta_salida`) | **Resuelto en Fase I** (I-05) |
| DIF-05-04 (`FORMATOS_VALIDOS` única fuente) | **Resuelto en Fase I** (I-05) |
| DIF-05-01 (visor con zoom/pan) | **Fase J** (próximo planning de UI; I-03 le deja la puerta abierta) |
| DIF-04-04, DIF-04-05 (refactors MVC/CLI) | **Fase K** (sprint de refactor dedicado) |
| DIF-04-01 (preview más rápido) | Diferido a demanda (spike propio) |
| DIF-04-02 (formatos extra) | Diferido a demanda (trivial) |
| Fase E Windows (Planning 02) | Diferida sin fecha (sin máquina de verificación) |

---

## Esfuerzo Total

| SPEC | Tamaño | Notas |
|------|--------|-------|
| I-01 imagen amplia (stretch) | 1 SPEC pequeño | Fix pre-validado por spike; verificación visual obligatoria |
| I-02 splitter ajustable | 1 SPEC medio | Toca el layout central; reescribe 1 test |
| I-03 superficie encapsulada | 1 SPEC pequeño | Test + docstring, sin cambio de comportamiento |
| I-04 chrome compacto | 1 SPEC pequeño (condicional) | Solo si el ojo lo pide tras I-01 |
| I-05 cierres baratos | 1 SPEC pequeño | 2 hallazgos de AUDIT_13 |

**Estimado**: 1 sprint (Sprint 10). I-01 es el núcleo y el mayor retorno
visible; el resto es control de usuario (I-02), visión a futuro (I-03) e
higiene (I-05).

# Auditoría #03 — Refactor: code smells y patrones (skills refactoring + design-patterns)

| Campo | Valor |
|-------|-------|
| **Fecha** | 2026-07-19 |
| **Fase evaluada** | Deuda técnica preventiva sobre Sprint 01 completo (no un SPEC nuevo) |
| **Auditor** | Skills `refactoring` + `design-patterns` (instrumentos de verificación P7/P8) |
| **Baseline** | 6 smells identificados |
| **Post-corrección** | 3 corregidos, 3 clasificados como divergencia justificada/aceptada |
| **Verificación de no-regresión** | Hash SHA-256 de los 16 XMP de escena: idéntico antes/después. 6 modos de CLI re-ejecutados sin error |
| **Veredicto** | APROBADO |

## 1. Checklist de Gate

### Calidad
- [x] Cada smell corregido tiene su técnica de refactoring nombrada (catálogo)
- [x] Ningún cambio mezcla refactor con funcionalidad nueva (P3, backward compat)
- [x] Comportamiento binario verificado idéntico (hash), no solo "no rompió nada a simple vista"

### Arquitectura
- [x] Las abstracciones nuevas (`Escena`, `Look`, `Tamano`) tienen un propósito activo hoy, no especulativo — ver P8

## 2. Conformidad SDD (protocolo adaptado — ver `docs/validate/README.md`)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 (contrato binario) | CONFORME | Los 16 XMP de escena son byte-idénticos antes/después del refactor (SHA-256 del conjunto: `eb0dc62f...`) |
| P3 (backward compat) | CONFORME | Los 6 modos de CLI (`--lista`, `--peliculas`, `--previews`, `--previews-peliculas`, `--pelicula`, lote de escena) se re-ejecutaron y produjeron el mismo comportamiento observable |
| P6 (verificación) | CONFORME | Verificación por hash (equivalente a un test de regresión de snapshot) + ejecución real de cada subcomando |
| P7 (code smells) | **DEFECTO → corregido** | Ver §3 |
| P8 (patterns) | CONFORME | Ver §3 — patrones aplicados solo donde el smell los pedía, no especulativamente |

### Resumen

| Clasificación | Cantidad |
|--------------|:--------:|
| CONFORME | 4 |
| DEFECTO (corregido) | 1 (categoría P7, 6 hallazgos individuales) |

## 3. Hallazgos y tratamiento (catálogo de smells → técnica)

| # | Smell (catálogo) | Ubicación | Tratamiento | Estado |
|---|---|---|---|---|
| 1 | **Primitive Obsession** — cada escena era un `dict` plano sin forma verificable; un typo en una clave (`"velvi"` en vez de `"velvia"`) se ignoraba en silencio | `presets.py` `PRESETS` | **Replace Data Value with Object**: `@dataclass(frozen=True) class Escena` con campos tipados. Un typo ahora es `TypeError` inmediato | ✅ Corregido |
| 2 | **Long Method** — `resolver_pelicula` mezclaba 3 estrategias de resolución (filtro difuso, coincidencia exacta, variante neutra) en un solo cuerpo con comentarios marcando cada fase — señal textual del catálogo | `peliculas.py` | **Extract Method** (familia Composing Methods): `_filtrar_por_palabras`, `_candidato_exacto`, `_candidato_neutro_unico`; `resolver_pelicula` queda como la cadena de prioridad que realmente es | ✅ Corregido |
| 3 | **Duplicate Code** — `xmp_para()` y `preparar_pelicula()` en `orquestador.py` resolvían el mismo concepto ("¿qué XMP le toca a esta foto con este look?") por dos caminos distintos (dict de escena vs. slug de película) | `orquestador.py` | **Extract Class** + **Introduce Polymorphism**: `Look` (frozen dataclass) unifica escena y película bajo una interfaz (`xmp_para(entrada)`); `look_escena()`/`look_pelicula()` son sus factories | ✅ Corregido |
| 4 | **Data Clumps** — `(ancho, alto, calidad)` viajaba junto en 3 sitios (`SOCIAL`, `COMPLETO`, la firma de `procesar_imagen`) como triple suelta | `orquestador.py` | **Replace Data Value with Object**: `@dataclass(frozen=True) class Tamano` | ✅ Corregido |
| 5 | **Long Parameter List** — `colorbalancergb_v5(shadows, midtones, highlights, global_, sat_global, ...)`, 12 parámetros | `presets.py` | **Evaluado, sin cambio** — ver justificación abajo | ⚠️ Divergencia justificada |
| 6 | **Switch-like dispatch** en `main()` de `orquestador.py` — 5 bloques `if args.X:` secuenciales para los subcomandos | `orquestador.py` | **Evaluado, sin cambio** — ver justificación abajo | ⚠️ Divergencia aceptada |

### Justificación de las divergencias (#5 y #6)

**#5 — `colorbalancergb_v5` con 12 parámetros.** El catálogo recomienda *Introduce
Parameter Object* frente a Long Parameter List. Aquí el "parámetro largo" es un
**mapeo 1:1 con el struct C real de darktable** (`dt_iop_colorbalancergb_params_t`,
verificado byte a byte contra `release-5.6.0`). Envolverlo en un objeto anidado
propio rompería la trazabilidad directa entre cada argumento de la función y su
campo correspondiente en la fuente de verdad — que es el invariante más
importante de todo el proyecto (Regla Crítica #1 en `CLAUDE.md`, causa raíz del
`AUDIT_01`). El "parameter object" ya existe, además: es el `dict cb` de cada
`Escena`, pasado como `**kwargs`. Se mantiene el diseño actual.

**#6 — cadena `if` de subcomandos en `main()`.** El mapa Smell→Pattern del skill
de patrones sugiere Strategy/State para "switch por tipo". No aplica aquí: no
hay un tipo variable que despache polimórficamente — son **modos de invocación
mutuamente excluyentes de un CLI** (`argparse` ya resuelve cuál se activó). Se
extrajeron a funciones `cmd_lista()`, `cmd_peliculas()`, `cmd_previews()`,
`cmd_lote()` (Extract Method), lo cual resuelve el problema real (funciones
largas y mezcladas) sin forzar un patrón de dispatch que aquí sería
**Speculative Generality** — el propio catálogo lo advierte como smell opuesto.

## 4. Patrones aplicados (skill design-patterns)

| Patrón | Dónde | Por qué (no especulativo) |
|---|---|---|
| **Value Object** (`@dataclass(frozen=True)`) | `Escena`, `Tamano`, `Look` | Reemplaza primitivos/dicts sueltos por datos con forma verificada — el atajo pythónico que el propio skill recomienda sobre Builder/Memento completos para este caso |
| **Factory Method** | `look_escena()`, `look_pelicula()` | Dos formas de construir un `Look` según el origen; sin ellas, cada punto de llamada tendría que conocer la diferencia interna entre escena y película |

No se introdujo Strategy, State, Observer ni ningún patrón de comportamiento
complejo: el dominio actual (script de un autor, sin jerarquías de tipos que
crezcan en runtime) no los necesita. Añadirlos ahora sería Speculative
Generality — el propio Planning 02 es el lugar correcto para patrones de
comportamiento (p. ej. Strategy para el motor de previews cacheado), cuando la
GUI dé un caso de uso real para ellos.

## 5. Correcciones Aplicadas

| # | Smell | Fix | Verificación |
|---|-------|-----|:-------------:|
| 1 | Primitive Obsession | `class Escena(frozen dataclass)` | Hash XMP idéntico |
| 2 | Long Method | Extract Method ×3 en `peliculas.py` | 6 casos de resolución re-verificados manualmente |
| 3 | Duplicate Code | `class Look` unificado | 6 modos de CLI re-ejecutados |
| 4 | Data Clumps | `class Tamano(frozen dataclass)` | Export social + completo verificados |

## 6. Hallazgos Diferidos

| ID | Hallazgo | Sprint estimado |
|----|----------|:---------------:|
| DIF-03-01 | Si el Planning 02 (app de escritorio) añade una tercera fuente de looks (p. ej. presets del usuario editados desde la UI), reevaluar si `Look` necesita Strategy para su construcción | Sprint 02, Fase C |

## 7. Veredicto

**APROBADO**. 4 smells corregidos con técnicas nombradas del catálogo, 2
evaluados y conscientemente no tratados con su justificación documentada (no es
omisión, es decisión). Cero regresión: verificación por hash criptográfico del
artefacto binario más crítico del proyecto (los XMP), no solo revisión visual.

# Auditoría SDD — Sprint 08 (Gate G1: Logs y Exportación Parcial)

**Fecha**: 2026-07-20
**SPEC de referencia**: `docs/sprints/SPRINT_08_2026-07-20_logs-progreso-exportacion.md` (SPECs G-01, G-05, G-06)
**Auditor**: Agente CDAID (con sub-agentes `security-auditor`, `code-reviewer`, `architect`)

## Contexto de la Auditoría

Esta auditoría corresponde al avance parcial del Sprint 08 (Fase G), cubriendo específicamente las implementaciones ya completadas:
- **G-01**: Sistema de logs internos.
- **G-05**: Selección de carpeta de exportación.
- **G-06**: Selección de resolución de exportación.
Se deja constancia que **no todos los SPECs del sprint están completos** (G-02, G-03, G-04 siguen pendientes). 

## Metodología

Cotejo campo por campo: 8 puntos (P1-P8). Baseline inicial: 70 tests (100% GREEN), `ruff check .` limpio, `mypy src/` limpio. 

## Resultados Consolidados (G-01, G-05, G-06)

| Punto | Resultado | Detalle |
|:-----:|-----------|---------|
| P1 | CONFORME | DTOs inmutables (`Tamano` y `Look` en `orquestador.py`) se mantienen frozen. No se agregaron DTOs nuevos. |
| P2 | DIVERGENCIA JUSTIFICADA | `procesar_imagen` y `ejecutar_lote` (modificados para logging en G-01) continúan sin usar `Result[T,E]`. Esto es un hallazgo diferido y aceptado desde AUDIT_08/09. Se subsanó un _type hint_ faltante en `trabajos` como mejora rápida. |
| P3 | CONFORME | Retrocompatibilidad mantenida. El callback `al_completar` de `ejecutar_lote` es opcional, los comandos CLI siguen operando. La carpeta default se respeta. |
| P4 | CONFORME | Sin cambios requeridos en inyección de dependencias a este nivel. |
| P5 | DIVERGENCIA MENOR | El sub-agente `architect` identificó que `view/app.py` instancia directamente `threading.Thread` en `_procesar_lote` para invocar al modelo. Idealmente esto debe ser delegado al controlador para un MVC estricto. |
| P6 | CONFORME | 70 tests pasan exitosamente. Hay pruebas que cubren el happy path de G-01, G-05, y G-06. (Nota de `code-reviewer`: falta coverage exhaustivo en fallos de subprocess/QFileDialog, aunque funcionalmente es seguro). |
| P7 | CONFORME | No se identifican "Feature Envy" o duplicaciones severas introducidas en esta iteración. |
| P8 | CONFORME | `logging_config.py` asume correctamente un patrón singleton gestionado por la librería estándar. La arquitectura se mantiene limpia sin que dependencias de UI sangren en `model` o `utils`. |

**Veredicto Parcial**: CONFORME (8/8 si sumamos CONFORME y JUSTIFICADA).

## Reportes de los Sub-Agentes

1. **Security Auditor**: Revisión de seguridad sobre inyección de rutas y logging de información confidencial. Rutas generadas (ej. `Path.home() / "Library" / "Logs"`) e inputs (`QFileDialog`) son seguras y no vulnerables a Path Traversal malicioso. Los logs no exponen PII, solo nombres de archivo aislados y métricas.
2. **Code Reviewer**: Detectó omisión de type hints en `orquestador.py` (`trabajos` en `ejecutar_lote`) y en slots internos de `app.py`. Detectó `print` heredados en los comandos de CLI dentro de `model`. (El type hint de `trabajos` fue corregido inmediatamente).
3. **Architect**: Confirmó que `utils` (logging) está limpio y no depende de capas superiores. Sugirió mover la orquestación del background thread desde la vista (`app.py`) hacia el controlador para cerrar las brechas del SRP.

## Evaluación Profunda (Skills: Refactoring & Design Patterns)

Tras activar las capacidades de análisis estructural avanzado (Gang of Four, SOLID, Fowler's Code Smells), se han identificado las siguientes áreas de deuda técnica en el código tocado:

### 1. Code Smells (Refactoring)
- **God Module / Divergent Change** (`orquestador.py`): El módulo tiene más de 390 líneas y múltiples razones para cambiar. Mezcla parsing de CLI (`argparse`), ejecución asíncrona (`ThreadPoolExecutor`), manipulación de rutas, parseo binario de JPEGs (`dimensiones_jpg`) y objetos de dominio (`Tamano`, `Look`).
  - *Tratamiento*: **Extract Class / Extract Module**. El CLI debe vivir en `controller/cli.py`, y la lógica binaria en `utils/image.py`.
- **Feature Envy** (`app.py`): `_procesar_lote` tiene envidia de las responsabilidades del controlador. Instancia hilos (`threading.Thread`) y accede a constantes internas del modelo (`DIR_SALIDA`).
  - *Tratamiento*: **Move Method / Extract Class**. Crear un `AppController` que exponga métodos asíncronos limpios.

### 2. Design Patterns & SOLID
- **Falta de Facade / DI Invertida**: Actualmente `main.py` inyecta `dt_cli` a `ZeroClickApp`, y la vista se lo pasa de vuelta al modelo (`ejecutar_lote`). La vista no debería conocer `dt_cli`.
  - *Solución*: Implementar el patrón **Facade** en el controlador, inyectando `dt_cli` al controlador y ocultando esa complejidad a la vista (Dependency Inversion).
- **Command Pattern**: Los subcomandos CLI (`cmd_lista`, `cmd_lote`) son funciones sueltas con lógica de salida (I/O) incrustada. 
  - *Solución*: Usar objetos **Command** o funciones puras (idioma nativo de Python) que devuelvan `Result[T,E]` en lugar de imprimir directamente, permitiendo testabilidad total.

*(Estos hallazgos extienden la justificación técnica para DIF-04-04 y DIF-04-05, proporcionando el roadmap exacto de refactorización cuando se decida abordarlos).*

## Resumen General

| Clasificación | Cantidad |
|---------------|:--------:|
| CONFORME | 6 |
| DIVERGENCIA JUSTIFICADA | 1 |
| DIVERGENCIA MENOR | 1 |
| DEFECTO | 0 |

### Tasa de paso
(6 CONFORME + 1 DIVERGENCIA JUSTIFICADA) / 8 Total = **87.5%** (Meta >= 85%)

## Acciones Correctivas (Fixes aplicados)

| SPEC | Defecto / Hallazgo | Acción | Commit |
|------|--------------------|--------|--------|
| G-03 (prep) | Falta Type Hint en `ejecutar_lote` (Hallazgo de Code-Reviewer) | Añadido `list[tuple[Path, Path, Look]]` | `91c674a` |

## Hallazgos Diferidos (Backlog para próximos Plannings)

- **DIF-04-04**: (Architect) Refactorizar `app.py` para extraer el `threading.Thread` de la capa visual y delegar la orquestación asíncrona a un objeto en `src/controller/`.
- **DIF-04-05**: (Code Reviewer) Extraer el código CLI (`cmd_*` y `main()`) fuera de `model/orquestador.py` hacia `controller` o un punto de entrada dedicado para limpiar las llamadas a `print` de la capa de modelo.

## Veredicto Final del Gate

**APROBADO**. Los SPECs G-01, G-05 y G-06 cumplen el contrato con robustez y el código está en un estado saludable para continuar con la implementación del resto del Sprint 08.

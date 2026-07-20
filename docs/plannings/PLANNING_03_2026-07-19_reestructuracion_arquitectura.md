# Planning 03: Reestructuración Arquitectónica y Empaquetado

**Fecha:** 2026-07-19
**Propósito:** Alinear la arquitectura del proyecto `darktable-zero-click` (EdicionFotos) con el estándar de empaquetado y organización de directorios establecido en el repositorio de referencia `GestionExpedienteElectronico_Version1`.

## Contexto y Motivación
Tras la finalización exitosa del empaquetado en macOS (Fase D de Planning 02), se ha decidido pausar el desarrollo de la Fase E (Windows) para revisar y estandarizar la arquitectura. El objetivo es facilitar la mantenibilidad, homogeneizar la estructura de nuestros repositorios y adoptar un patrón más claro de separación de responsabilidades (MVC/Clean Architecture), así como aislar las configuraciones de `PyInstaller`.

## Análisis de la Estructura de Referencia
En base a `GestionExpedienteElectronico_Version1`, la estructura deseada adopta:
- Un directorio `src/` centralizado.
- Separación estricta en subpaquetes lógicos: `src/model/`, `src/controller/`, `src/view/`, `src/utils/`, `src/assets/`.
- Un directorio `config/` (para los `.spec` de PyInstaller y scripts de compilación).
- Un directorio `docs/` con soporte para MkDocs (`docs/source/`).

## Alcance de la Reestructuración (Fase F)

### F-01: Migración a estructura `src/` y MVC
- **Acción:** Mover el paquete `zeroclick/` dentro de un esquema `src/`.
- **Acción:** Reclasificar los módulos actuales (`orquestador.py`, `motor_previews`, `ui/`, `plataforma.py`) hacia `model/`, `view/` y `controller/`.
- **Esfuerzo:** Alto (requiere actualizar imports en todo el proyecto y tests).

### F-02: Reorganización de Configuración y Empaquetado
- **Acción:** Mover `build_app.py` y archivos relacionados de PyInstaller hacia el directorio `config/`.
- **Acción:** Aislar recursos (presets y luts) en `src/assets/`.
- **Esfuerzo:** Medio.

### F-03: Adaptación de la Documentación
- **Acción:** Transicionar la estructura de `docs/` para que soporte MkDocs (`docs/source/`) sin perder la compatibilidad del framework SDD (Sprints, Validates, Plannings).
- **Esfuerzo:** Bajo.

---

## Roadmap / Ejecución
*La Fase E (Windows) ha sido diferida hasta completar esta reestructuración.*

1. **Sprint 06 (Arquitectura):** Se abordarán F-01 y F-02. Todos los tests deben seguir pasando (100% GREEN) después de la migración.
2. **Sprint 07 (Documentación):** Se abordará F-03.

**Siguiente Paso Inmediato:** Validar y aprobar este Planning con el usuario, para luego inicializar el **Sprint 06** e implementar la F-01.

---

## Estado (actualizado 2026-07-20)

**F-01 y F-02: hechos.** Sprint 06 cerrado — ver [AUDIT_09](../validate/AUDIT_09_2026-07-20_GATE_F6_SRC-MVC.md).
La estructura real terminó siendo el layout **literal** del repo de referencia
(paquetes planos `model`/`view`/`controller`/`utils`/`assets` bajo `src/`, sin
envoltorio `zeroclick`), decisión confirmada explícitamente con el usuario tras
encontrar que el repo de referencia no es un paquete pip-instalable (no tiene
`pyproject.toml`) — este proyecto sí lo sigue siendo, vía `package-dir` en
`pyproject.toml`. **F-03 sigue sin iniciar** (Sprint 07, transición a MkDocs).

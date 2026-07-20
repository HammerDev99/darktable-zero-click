# Sprint 07: Documentación MkDocs

**Fecha:** 2026-07-20
**Contexto:**
Tras completar la reestructuración MVC en el Sprint 06, continuamos con la Fase F-03 del Planning 03: adaptar la carpeta `docs/` para que soporte MkDocs (`docs/source/`) sin romper la compatibilidad de SDD (Sprints, Plannings, Validates).

## Metas del Sprint 07

**Objetivo Principal:** Transicionar la estructura de `docs/` para soporte de MkDocs (`docs/source/`).

### SPEC-03-F03: Adaptación de la Documentación a MkDocs

| Campo | Valor |
|-------|-------|
| **Origen** | F-03 de PLANNING_03 |
| **Archivos** | `mkdocs.yml`, `docs/source/index.md`, `pyproject.toml` |
| **Prioridad** | P1 — base de documentación |
| **Estado** | `[ ]` pendiente |

**Cambios requeridos**:
1. Crear el directorio `docs/source/`.
2. Crear archivo `docs/source/index.md` como punto de entrada de la doc de MkDocs.
3. Crear `mkdocs.yml` en la raíz configurando `docs_dir: 'docs/source'`.
4. Agregar dependencias `mkdocs` y `mkdocs-material` a la sección `dev` en `pyproject.toml`.

**Criterios de aceptación**:
- [ ] La carpeta `docs/source/` existe y tiene un `index.md`.
- [ ] `mkdocs.yml` existe en la raíz y tiene `docs_dir: 'docs/source'`.
- [ ] Las carpetas SDD (`plannings`, `sprints`, `validate`) se mantienen en `docs/` y no son interferidas por MkDocs.
- [ ] Test unitario `tests/test_docs.py` valida la presencia y configuración correcta de estos archivos (TDD).

## Validaciones SDD

- **Tests Totales Actuales:** 60
- Todo debe seguir verde.

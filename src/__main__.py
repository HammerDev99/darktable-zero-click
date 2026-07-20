"""Punto de entrada principal para empaquetado (SPEC-S05-D1, migrado a src/ MVC)."""

import sys

if getattr(sys, "frozen", False):
    from src.view.main import iniciar_app
else:
    from view.main import iniciar_app

if __name__ == "__main__":
    iniciar_app()

"""Shim de compatibilidad: preserva `python3 orquestador.py ...` tras la
extraccion del nucleo a src/model/ (SPEC-S02-A1, migrado en Sprint 06). La
logica real vive en src/model/orquestador.py."""
import sys

from model.orquestador import main

if __name__ == "__main__":
    sys.exit(main())

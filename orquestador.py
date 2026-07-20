"""Shim de compatibilidad: preserva `python3 orquestador.py ...` tras la
extraccion del nucleo a zeroclick/ (SPEC-S02-A1). La logica real vive en
zeroclick/orquestador.py."""
import sys

from zeroclick.orquestador import main

if __name__ == "__main__":
    sys.exit(main())

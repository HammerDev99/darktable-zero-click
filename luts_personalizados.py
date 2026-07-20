"""Shim de compatibilidad: preserva `python3 luts_personalizados.py` tras la
extraccion del nucleo a src/model/ (SPEC-S02-A1, migrado en Sprint 06). La
logica real vive en src/model/luts_personalizados.py."""
from model.luts_personalizados import main

if __name__ == "__main__":
    main()

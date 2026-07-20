"""Shim de compatibilidad: preserva `python3 presets.py` tras la extraccion
del nucleo a src/model/ (SPEC-S02-A1, migrado en Sprint 06). La logica real
vive en src/model/presets.py."""
from model.presets import main

if __name__ == "__main__":
    main()

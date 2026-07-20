"""Shim de compatibilidad: preserva `python3 presets.py` tras la extraccion
del nucleo a zeroclick/ (SPEC-S02-A1). La logica real vive en zeroclick/presets.py."""
from zeroclick.presets import main

if __name__ == "__main__":
    main()

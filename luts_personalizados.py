"""Shim de compatibilidad: preserva `python3 luts_personalizados.py` tras la
extraccion del nucleo a zeroclick/ (SPEC-S02-A1). La logica real vive en
zeroclick/luts_personalizados.py."""
from zeroclick.luts_personalizados import main

if __name__ == "__main__":
    main()

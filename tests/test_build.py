"""Tests para el script de empaquetado y firma (SPEC-S05-D2)."""

import os
from pathlib import Path

from build_app import firmar_app

def test_firmar_app_ad_hoc(tmp_path: Path):
    # Simular una estructura .app
    app_dir = tmp_path / "ZeroClick.app"
    app_dir.mkdir()
    
    # Debe soportar firma ad-hoc (-), devolviendo True si no hay errores
    resultado = firmar_app(app_dir, identidad="-")
    assert resultado is True

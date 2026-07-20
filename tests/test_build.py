"""Tests para el script de empaquetado y firma (SPEC-S05-D2)."""

from pathlib import Path

from build_app import firmar_app


def test_firmar_app_ad_hoc(tmp_path: Path):
    # Simular una estructura .app
    app_dir = tmp_path / "ZeroClick.app"
    app_dir.mkdir()
    
    # Mockear subprocess.run para no requerir un bundle real
    from unittest.mock import patch
    
    with patch("subprocess.run") as mock_run:
        mock_run.returncode = 0
        mock_run.return_value.returncode = 0
        
        resultado = firmar_app(app_dir, identidad="-")
        assert resultado is True
        mock_run.assert_called_once()

"""Tests para el script de empaquetado y firma (SPEC-S05-D2)."""

import plistlib
from pathlib import Path
from unittest.mock import patch

from build_app import _actualizar_info_plist, firmar_app, generar_icns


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


def test_generar_icns_retorna_none_fuera_de_macos(tmp_path: Path):
    """H-02 (Planning 05, riesgo de plataforma): iconutil no existe fuera de
    macOS — el build debe seguir sin icono, no fallar (Windows ya diferido)."""
    with patch("build_app.subprocess.run") as mock_run:
        resultado = generar_icns(
            tmp_path / "zeroclick.png", tmp_path / "zeroclick.icns", sistema="Windows"
        )
    assert resultado is None
    mock_run.assert_not_called()


def test_generar_icns_en_macos_invoca_sips_e_iconutil(tmp_path: Path):
    png = tmp_path / "zeroclick.png"
    png.write_bytes(b"fake png")
    salida = tmp_path / "zeroclick.icns"

    with patch("build_app.subprocess.run") as mock_run:
        mock_run.return_value.returncode = 0
        resultado = generar_icns(png, salida, sistema="Darwin")

    assert resultado == salida
    comandos = [llamada.args[0][0] for llamada in mock_run.call_args_list]
    assert "sips" in comandos
    assert "iconutil" in comandos


def test_actualizar_info_plist_agrega_cfbundledisplayname(tmp_path: Path):
    """H-01 (defecto encontrado durante H-02): CFBundleDisplayName no tiene
    flag CLI en PyInstaller, solo lo soporta el .spec — y el .spec no es la
    fuente de verdad del build (ver README §6.10). Se post-procesa el
    Info.plist ya generado en vez de depender del .spec."""
    app_path = tmp_path / "ZeroClick.app"
    (app_path / "Contents").mkdir(parents=True)
    plist_path = app_path / "Contents" / "Info.plist"
    with open(plist_path, "wb") as f:
        plistlib.dump({"CFBundleName": "ZeroClick"}, f)

    _actualizar_info_plist(app_path, {"CFBundleDisplayName": "Darktable Zero Click"})

    with open(plist_path, "rb") as f:
        datos = plistlib.load(f)
    assert datos["CFBundleDisplayName"] == "Darktable Zero Click"
    assert datos["CFBundleName"] == "ZeroClick"  # no borra lo existente

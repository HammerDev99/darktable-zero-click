"""Tests para el selector de fotos (SPEC-S04-C1)."""

from pathlib import Path

from PySide6.QtWidgets import QHBoxLayout
from pytestqt.qtbot import QtBot

from view.app import ZeroClickApp
from view.selector import SelectorFotos


def _jpeg_sintetico(ancho: int, alto: int) -> bytes:
    """Retorna un JPEG sintético mínimo."""
    sof0 = (b"\xff\xc0" + (17).to_bytes(2, "big") + b"\x08"
            + alto.to_bytes(2, "big") + ancho.to_bytes(2, "big") + b"\x01\x00\x00\x00")
    return b"\xff\xd8" + sof0


def test_app_instantiation(qtbot: QtBot):
    app = ZeroClickApp(None)
    qtbot.addWidget(app)
    assert app.windowTitle() == "Darktable Zero Click"


def test_app_visor_recibe_mas_ancho_que_panel_de_controles(qtbot: QtBot):
    """H-04 (ajuste post-verificación visual, Planning 05): los paneles del
    visor se veían pequeños incluso ya sin el bug de layout — el visor debe
    reclamar proporcionalmente más ancho que el panel de controles."""
    app = ZeroClickApp(None)
    qtbot.addWidget(app)

    layout = app.centralWidget().layout()
    assert isinstance(layout, QHBoxLayout)
    assert layout.stretch(1) >= 3 * layout.stretch(0)


def test_selector_instantiation(qtbot: QtBot):
    selector = SelectorFotos()
    qtbot.addWidget(selector)
    assert selector.btn_abrir is not None
    assert selector.lista_fotos is not None


def test_selector_carga_fotos_con_aviso_upscale(qtbot: QtBot, tmp_path: Path):
    # Crear carpeta con 2 fotos: una grande y una chica
    dir_fotos = tmp_path / "fotos"
    dir_fotos.mkdir()
    foto_ok = dir_fotos / "foto_ok.jpg"
    foto_ok.write_bytes(_jpeg_sintetico(2000, 3000))
    foto_chica = dir_fotos / "foto_chica.jpg"
    foto_chica.write_bytes(_jpeg_sintetico(800, 600))
    
    selector = SelectorFotos()
    qtbot.addWidget(selector)
    
    # Cargar el directorio
    selector.cargar_directorio(dir_fotos)
    
    assert selector.lista_fotos.count() == 2
    
    # Comprobar estado del primer ítem (chica)
    item_chica = selector.lista_fotos.item(0)
    assert "800x600" in item_chica.text()
    assert "[AVISO" in item_chica.text()
    
    # Comprobar estado del segundo ítem (ok)
    item_ok = selector.lista_fotos.item(1)
    assert "2000x3000" in item_ok.text()
    assert "[AVISO]" not in item_ok.text()


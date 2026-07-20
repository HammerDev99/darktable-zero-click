"""Tests para el visor comparativo (SPEC-S04-C3)."""

from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot
from pathlib import Path

from zeroclick.ui.visor import VisorComparativo
from zeroclick.motor_previews import ColaPreviews


def test_visor_instantiation(qtbot: QtBot):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)
    
    assert visor.lbl_imagen is not None
    assert visor.lbl_estado.text() == "Esperando selección..."
    cola.apagar()


def test_visor_solicita_preview(qtbot: QtBot, tmp_path: Path):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)
    
    # Simular una foto y un look
    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    
    visor.cargar_preview(foto, "profundo", dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)
    
    assert "Generando preview" in visor.lbl_estado.text()
    cola.apagar()

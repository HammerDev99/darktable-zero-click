"""Tests para el visor comparativo (SPEC-S04-C3)."""

from pathlib import Path

from pytestqt.qtbot import QtBot

from zeroclick.motor_previews import ColaPreviews
from zeroclick.ui.visor import VisorComparativo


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
    
    from zeroclick.orquestador import look_escena
    look = look_escena("profundo")
    
    # Simular los XMPs requeridos por Look
    look.xmp_raw.parent.mkdir(exist_ok=True, parents=True)
    look.xmp_raw.write_bytes(b"xmp_raw")
    look.xmp_jpg.write_bytes(b"xmp_jpg")
    
    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)
    
    assert "Generando preview" in visor.lbl_estado.text()
    cola.apagar()

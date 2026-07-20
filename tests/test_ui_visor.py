"""Tests para el visor comparativo (SPEC-S04-C3)."""

from pathlib import Path

from PySide6.QtGui import QColor, QPixmap
from pytestqt.qtbot import QtBot

from controller.motor_previews import ColaPreviews
from model.orquestador import Look
from view.visor import VisorComparativo


def _mock_look(tmp_path: Path) -> Look:
    """Look con XMPs en tmp_path — nunca contra src/assets/presets/ real:
    look_escena("natural") resuelve ahí y estos tests, al escribir XMP falsos,
    corrompían los presets reales del proyecto en cada corrida (ver
    PLANNING_04, hallazgo colateral)."""
    xmp = tmp_path / "dummy.xmp"
    xmp.write_bytes(b"xmp_content")
    return Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)


def test_visor_instantiation(qtbot: QtBot):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    assert visor.lbl_imagen is not None
    assert visor.lbl_original is not None
    assert visor.lbl_estado.text() == "Esperando selección..."
    cola.apagar()


def test_visor_carga_original_sincronicamente(qtbot: QtBot, tmp_path: Path):
    """El panel Original se llena directo del archivo fuente, sin pasar por
    darktable — solo la Editada depende de la ColaPreviews async."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.jpg"
    pix = QPixmap(10, 10)
    pix.fill(QColor("red"))
    pix.save(str(foto), "JPG")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert not visor.lbl_original.pixmap().isNull()
    cola.apagar()


def test_visor_original_no_decodificable_muestra_aviso(qtbot: QtBot, tmp_path: Path):
    """Un RAW real (CR2/NEF/...) no lo decodifica QPixmap: se avisa en vez de
    dejar una imagen rota en el panel Original."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.cr2"
    foto.write_bytes(b"esto no es un jpeg valido")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert "no disponible" in visor.lbl_original.text().lower()
    cola.apagar()


def test_visor_solicita_preview(qtbot: QtBot, tmp_path: Path):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)
    
    # Simular una foto y un look
    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)
    
    assert "Generando preview" in visor.lbl_estado.text()
    cola.apagar()

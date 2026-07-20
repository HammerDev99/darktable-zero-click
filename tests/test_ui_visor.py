"""Tests para el visor comparativo (SPEC-S04-C3)."""

from pathlib import Path

from PySide6.QtGui import QColor, QPixmap
from pytestqt.qtbot import QtBot

from controller.motor_previews import ColaPreviews
from view.visor import VisorComparativo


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

    from model.orquestador import look_escena
    look = look_escena("natural")
    look.xmp_raw.parent.mkdir(exist_ok=True, parents=True)
    look.xmp_raw.write_bytes(b"xmp_raw")
    look.xmp_jpg.write_bytes(b"xmp_jpg")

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

    from model.orquestador import look_escena
    look = look_escena("natural")
    look.xmp_raw.parent.mkdir(exist_ok=True, parents=True)
    look.xmp_raw.write_bytes(b"xmp_raw")
    look.xmp_jpg.write_bytes(b"xmp_jpg")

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
    
    from model.orquestador import look_escena
    look = look_escena("profundo")
    
    # Simular los XMPs requeridos por Look
    look.xmp_raw.parent.mkdir(exist_ok=True, parents=True)
    look.xmp_raw.write_bytes(b"xmp_raw")
    look.xmp_jpg.write_bytes(b"xmp_jpg")
    
    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)
    
    assert "Generando preview" in visor.lbl_estado.text()
    cola.apagar()

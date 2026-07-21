"""Tests para el generador del icono maestro (SPEC-S09-H02).

Nota de proceso: dibujar_icono() se implementó como spike visual (2 variantes
generadas y mostradas al usuario para elegir, ver Planning 05) antes de este
test — no siguió TDD estricto porque no hay forma útil de escribir un test
de una decisión de diseño visual antes de poder verla. El resto de H-02
(wiring de icono en runtime y en el build) sí sigue RED/GREEN normal."""

from pytestqt.qtbot import QtBot

from assets.icon.generar_icono import SALIDA, TAMANO, dibujar_icono


def test_dibujar_icono_tiene_el_tamano_maestro(qtbot: QtBot):
    pixmap = dibujar_icono()
    assert not pixmap.isNull()
    assert pixmap.width() == TAMANO
    assert pixmap.height() == TAMANO


def test_icono_maestro_esta_versionado():
    """El PNG maestro (fuente de verdad, D2 de Planning 05) debe existir en
    el repo — no se genera en cada build, se versiona."""
    assert SALIDA.exists()
    assert SALIDA.name == "zeroclick.png"

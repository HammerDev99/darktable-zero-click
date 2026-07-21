"""Tests para el acotado de ventana a la pantalla (SPEC-S09-H03).

El backend `offscreen` que usan estos tests reporta una pantalla falsa de
800x800 (verificado en el spike de Planning 05) — útil para probar la
*lógica* de acotado de forma determinista, pero no reemplaza la verificación
visual en la máquina de 13" real (offscreen no propaga size hints)."""

from PySide6.QtCore import QRect
from pytestqt.qtbot import QtBot

from view.app import ZeroClickApp, _tamano_acotado


def test_tamano_acotado_respeta_pantalla_pequena():
    disponible = QRect(0, 0, 800, 600)
    tam = _tamano_acotado(disponible, ancho_deseado=1400, alto_deseado=900)
    assert tam.width() == 720  # 800 * 0.9
    assert tam.height() == 540  # 600 * 0.9


def test_tamano_acotado_respeta_deseado_en_pantalla_grande():
    disponible = QRect(0, 0, 4000, 3000)
    tam = _tamano_acotado(disponible, ancho_deseado=1400, alto_deseado=900)
    assert tam.width() == 1400
    assert tam.height() == 900


def test_app_tiene_minimo_usable_para_pantalla_de_13(qtbot: QtBot):
    """Planning 05, D4: piso usable que quepa en 11"-13" (objetivo <= 1000x640)."""
    app = ZeroClickApp(None)
    qtbot.addWidget(app)

    assert 0 < app.minimumSize().width() <= 1000
    assert 0 < app.minimumSize().height() <= 640


def test_app_se_acota_a_la_pantalla_disponible_al_arrancar(qtbot: QtBot):
    """Con la pantalla falsa de offscreen (800x800) y un tamaño deseado mayor
    (1400x900), la ventana debe terminar en el 90% de lo disponible (720x720),
    nunca en el tamaño deseado ni fuera de la pantalla."""
    app = ZeroClickApp(None)
    qtbot.addWidget(app)

    assert app.size().width() == 720
    assert app.size().height() == 720

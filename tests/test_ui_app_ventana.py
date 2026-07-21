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
    """Con la pantalla falsa de offscreen (800x800): el 90% disponible da
    720x720, pero el ancho mínimo usable (1000, ver D4) es mayor que eso, así
    que Qt no deja bajar de ahí — el ancho queda en el piso mínimo (1000, no
    en el deseado de 1400 ni en el 90% de 720) y el alto sí seguirá la regla
    del 90% (720 > el mínimo de 640). Una pantalla real de 13" nunca topa con
    este conflicto — 800pt de ancho disponible es más chico que cualquier Mac
    real; es un artefacto del backend offscreen."""
    app = ZeroClickApp(None)
    qtbot.addWidget(app)

    assert app.size().width() == 1000
    assert app.size().height() == 720

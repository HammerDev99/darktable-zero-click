"""Tests para el panel de looks (SPEC-S04-C2)."""

from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot

from zeroclick.ui.panel_looks import PanelLooks


def test_panel_looks_instantiation(qtbot: QtBot):
    panel = PanelLooks()
    qtbot.addWidget(panel)
    
    # Debe tener dos pestañas
    assert panel.tabs.count() == 2
    assert panel.tabs.tabText(0) == "Escenas"
    assert panel.tabs.tabText(1) == "Películas"


def test_panel_looks_puebla_escenas(qtbot: QtBot):
    panel = PanelLooks()
    qtbot.addWidget(panel)
    
    # Hay exactamente 8 escenas en PRESETS
    assert panel.lista_escenas.count() == 8


def test_panel_looks_puebla_peliculas(qtbot: QtBot):
    panel = PanelLooks()
    qtbot.addWidget(panel)
    
    # Hay al menos 294 películas
    assert panel.lista_peliculas.count() >= 294

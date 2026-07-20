"""Tests para el entrypoint principal (SPEC-S05-D1)."""

from PySide6.QtWidgets import QApplication
from pytestqt.qtbot import QtBot

from zeroclick.ui.main import iniciar_app


def test_main_inicializa_app(qtbot: QtBot):
    # iniciar_app debe configurar la UI principal
    app = iniciar_app(test_mode=True)
    qtbot.addWidget(app)
    
    # Verificamos integración
    assert app.windowTitle() == "Zero-Click"
    # Debe tener el layout principal configurado (selector + panel + visor)
    assert app.centralWidget() is not None

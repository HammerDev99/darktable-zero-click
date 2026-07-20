"""Tests para el entrypoint principal (SPEC-S05-D1)."""

from pytestqt.qtbot import QtBot

from zeroclick.ui.main import iniciar_app


def test_main_inicializa_app(qtbot: QtBot):
    # Mockear dt_cli para el test
    from pathlib import Path
    from unittest.mock import patch

    from zeroclick.resultado import Success
    
    with patch("zeroclick.ui.main.detectar_darktable") as mock_detectar:
        mock_detectar.return_value = Success(Path("/mock/darktable-cli"))
        
        # iniciar_app debe configurar la UI principal
        app = iniciar_app(test_mode=True)
        qtbot.addWidget(app)
        
        # Verificamos integración
        assert app.windowTitle() == "Zero-Click"
        # Debe tener el layout principal configurado (selector + panel + visor)
        assert app.centralWidget() is not None

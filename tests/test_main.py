"""Tests para el entrypoint principal (SPEC-S05-D1)."""

from pytestqt.qtbot import QtBot

from view.main import iniciar_app


def test_main_inicializa_app(qtbot: QtBot):
    # Mockear dt_cli para el test
    from pathlib import Path
    from unittest.mock import patch

    from utils.resultado import Success

    with patch("view.main.detectar_darktable") as mock_detectar:
        mock_detectar.return_value = Success(Path("/mock/darktable-cli"))
        
        # iniciar_app debe configurar la UI principal
        app = iniciar_app(test_mode=True)
        qtbot.addWidget(app)
        
        # Verificamos integración
        assert app.windowTitle() == "Darktable Zero Click"
        # Debe tener el layout principal configurado (selector + panel + visor)
        assert app.centralWidget() is not None


def test_main_fija_nombre_de_aplicacion(qtbot: QtBot):
    """H-01: el nombre visible en menú/dock debe ser 'Darktable Zero Click',
    no el nombre de carpeta/proceso (bug real observado en modo dev)."""
    from pathlib import Path
    from unittest.mock import patch

    from PySide6.QtWidgets import QApplication

    from utils.resultado import Success

    with patch("view.main.detectar_darktable") as mock_detectar:
        mock_detectar.return_value = Success(Path("/mock/darktable-cli"))

        app = iniciar_app(test_mode=True)
        qtbot.addWidget(app)

        assert QApplication.applicationName() == "Darktable Zero Click"
        assert QApplication.applicationDisplayName() == "Darktable Zero Click"


def test_main_fija_icono_de_aplicacion(qtbot: QtBot):
    """H-02: setWindowIcon da icono también en modo dev y en el dock (D2 de
    Planning 05), no solo en el .app empaquetado."""
    from pathlib import Path
    from unittest.mock import patch

    from PySide6.QtWidgets import QApplication

    from utils.resultado import Success

    with patch("view.main.detectar_darktable") as mock_detectar:
        mock_detectar.return_value = Success(Path("/mock/darktable-cli"))

        app = iniciar_app(test_mode=True)
        qtbot.addWidget(app)

        assert not QApplication.windowIcon().isNull()

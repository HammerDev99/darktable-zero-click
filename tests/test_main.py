"""Tests para el entrypoint principal (SPEC-S05-D1)."""

from pytestqt.qtbot import QtBot

from view.main import _conectar_marca_de_cierre, iniciar_app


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


def test_conectar_marca_de_cierre_registra_en_el_logger(qtbot: QtBot):
    """SPEC-S09-H06 (DIF-04-06): simétrico a la marca de arranque
    ('--- sesion iniciada ---', AUDIT_11) — sin marca de cierre, un archivo
    de log rotado no distingue una sesión que terminó normal de una que
    crasheó (el arranque de la siguiente sigue inmediatamente después)."""
    from PySide6.QtWidgets import QApplication

    class _LoggerFalso:
        def __init__(self):
            self.mensajes: list[str] = []

        def info(self, mensaje):
            self.mensajes.append(mensaje)

    app_qt = QApplication.instance()
    assert app_qt is not None
    logger_falso = _LoggerFalso()
    _conectar_marca_de_cierre(app_qt, logger_falso)

    app_qt.aboutToQuit.emit()

    assert "--- sesion cerrada ---" in logger_falso.mensajes

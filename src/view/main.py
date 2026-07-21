"""Punto de entrada principal para empaquetado (SPEC-S05-D1)."""

import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from utils.logging_config import configurar_logging
from utils.plataforma import detectar_darktable
from utils.resultado import Success
from view.app import ZeroClickApp

NOMBRE_APP = "Darktable Zero Click"
ICONO_PNG = Path(__file__).resolve().parent.parent / "assets" / "icon" / "zeroclick.png"


def _conectar_marca_de_cierre(app_qt: QCoreApplication, logger) -> None:
    """SPEC-S09-H06 (DIF-04-06): simétrico a la marca de arranque
    ('--- sesion iniciada ---', AUDIT_11) — sin marca de cierre, un archivo
    de log rotado no distingue una sesión que terminó normal de una que
    crasheó (el arranque de la siguiente sesión sigue inmediatamente)."""
    app_qt.aboutToQuit.connect(lambda: logger.info("--- sesion cerrada ---"))


def iniciar_app(test_mode=False) -> ZeroClickApp:
    """Inicializa la aplicación y verifica requisitos antes de mostrar la UI."""
    if not test_mode:
        logger = configurar_logging()
        app_qt = QApplication(sys.argv)
        _conectar_marca_de_cierre(app_qt, logger)

    # Fija el nombre visible en menú/dock (macOS usa si no el nombre de
    # carpeta/proceso en modo dev, ver Planning 05 D1). No requiere una
    # QApplication propia: en tests la crea pytest-qt.
    QApplication.setApplicationName(NOMBRE_APP)
    QApplication.setApplicationDisplayName(NOMBRE_APP)
    if ICONO_PNG.exists():
        QApplication.setWindowIcon(QIcon(str(ICONO_PNG)))

    # Validar que exista darktable
    resultado_dt = detectar_darktable()
    if not isinstance(resultado_dt, Success):
        if not test_mode:
            QMessageBox.critical(
                None, "Error", f"No se encontró darktable-cli:\n{resultado_dt.error}"
            )
            sys.exit(1)
        else:
            # En modo test, dejamos pasar la validación (mockearemos el valor)
            dt_cli = None
    else:
        dt_cli = resultado_dt.valor
            
    app = ZeroClickApp(dt_cli)
    
    if not test_mode:
        app.show()
        sys.exit(app_qt.exec())
        
    return app


if __name__ == "__main__":
    iniciar_app()

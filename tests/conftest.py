"""Fixtures compartidas de la suite.

Aislamiento de estado global del usuario: la suite NUNCA debe tocar
preferencias, logs ni assets reales de la maquina donde corre. Este proyecto
ya tuvo dos incidentes de esta clase:

- G-00 (Planning 04): tests que escribian XMP falsos sobre
  `src/assets/presets/*.xmp` reales, corrompiendo dos escenas en cada corrida.
- DEFECTO-02 (AUDIT_11): `ZeroClickApp` lee `QSettings("ZeroClick","ZeroClick")`
  real en su constructor. Si el usuario habia elegido alguna vez una carpeta de
  salida, `_procesar_lote()` hacia `mkdir` sobre esa ruta real durante los
  tests, fuera de `tmp_path` (verificado con un canario en la auditoria).
"""

import PySide6.QtCore
import pytest
from _pytest.monkeypatch import MonkeyPatch
from PySide6.QtCore import QSettings

ORGANIZACION_TEST = "ZeroClickTests"


@pytest.fixture(autouse=True, scope="session")
def _aislar_qsettings(tmp_path_factory):
    """Redirige cualquier QSettings construido durante la suite a un .ini temporal.

    En macOS, `QSettings(org, app)` usa NativeFormat y **ignora**
    `setDefaultFormat`, asi que redirigir solo con `setPath` no basta (verificado
    empiricamente durante AUDIT_11). Se sustituye la clase en el modulo por una
    factory que fuerza IniFormat, formato que si respeta `setPath`. El codigo de
    produccion hace `from PySide6.QtCore import QSettings` dentro del metodo, y
    ese import resuelve el atributo en tiempo de llamada, por lo que la
    sustitucion lo alcanza."""
    dir_settings = tmp_path_factory.mktemp("qsettings")
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(dir_settings)
    )

    def _qsettings_aislado(*_args, **_kwargs):
        return QSettings(
            QSettings.Format.IniFormat,
            QSettings.Scope.UserScope,
            ORGANIZACION_TEST,
            ORGANIZACION_TEST,
        )

    parche = MonkeyPatch()
    parche.setattr(PySide6.QtCore, "QSettings", _qsettings_aislado)
    yield dir_settings
    parche.undo()

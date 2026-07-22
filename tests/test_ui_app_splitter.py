"""Tests para el splitter ajustable entre panel de controles y visor (SPEC-S10-I02).

Reemplaza el QHBoxLayout con proporción 1:3 fija (H-04, Planning 05) por un
QSplitter con posición persistida en QSettings — da control directo al
usuario (arrastrar el divisor) en vez de una proporción fija en código.
Beneficia sobre todo a fotos horizontales, limitadas por ancho (spike de
Planning 06)."""

from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QSplitter
from pytestqt.qtbot import QtBot

from view.app import ZeroClickApp


def test_app_tiene_un_splitter_horizontal_con_controles_y_visor(qtbot: QtBot):
    app = ZeroClickApp(None)
    qtbot.addWidget(app)

    assert isinstance(app.splitter, QSplitter)
    assert app.splitter.orientation().name == "Horizontal"
    assert app.splitter.count() == 2
    assert app.splitter.widget(1) is app.visor


def test_splitter_por_defecto_da_mas_ancho_al_visor(qtbot: QtBot):
    """Sin estado guardado, mantiene la proporción 1:3 que ya se había
    verificado visualmente en Planning 05 (H-04)."""
    app = ZeroClickApp(None)
    qtbot.addWidget(app)
    app.show()

    tamanos = app.splitter.sizes()
    assert tamanos[1] >= 3 * tamanos[0]


def test_splitter_restaura_posicion_guardada_en_qsettings(qtbot: QtBot):
    app1 = ZeroClickApp(None)
    qtbot.addWidget(app1)
    app1.show()

    # Simula que el usuario arrastró el divisor a una proporción distinta.
    ancho_total = sum(app1.splitter.sizes())
    app1.splitter.setSizes([int(ancho_total * 0.5), int(ancho_total * 0.5)])
    app1._guardar_estado_splitter()

    try:
        app2 = ZeroClickApp(None)
        qtbot.addWidget(app2)
        app2.show()

        tamanos = app2.splitter.sizes()
        proporcion = tamanos[0] / sum(tamanos)
        assert 0.4 <= proporcion <= 0.6
    finally:
        # Limpieza (hallazgo de auditoría Sprint 09, mismo patrón que
        # carpeta_salida): la QSettings aislada es scope="session", así que
        # sin esto el estado guardado aquí contamina los tests siguientes.
        app1._settings.remove("splitter_estado")
        app1._settings.sync()


def test_splitter_con_estado_invalido_en_qsettings_usa_proporcion_por_defecto(
    qtbot: QtBot,
):
    """SPEC-S10-I02 (misma lección de DIF-04-08): un estado corrupto o que
    colapsaría un panel a un ancho inútil se ignora en vez de heredarlo roto."""
    settings = QSettings()
    settings.setValue("splitter_estado", b"esto no es un QByteArray de splitter valido")
    settings.sync()
    try:
        app = ZeroClickApp(None)
        qtbot.addWidget(app)
        app.show()

        tamanos = app.splitter.sizes()
        assert tamanos[1] >= 3 * tamanos[0]
    finally:
        settings.remove("splitter_estado")
        settings.sync()


def test_splitter_que_colapsaria_panel_de_controles_se_ignora(qtbot: QtBot, tmp_path: Path):
    """Un estado técnicamente válido para Qt, pero que deja el panel de
    controles en un ancho inútil (p. ej. de una pantalla muy distinta), se
    descarta a favor de la proporción por defecto."""
    app_previo = ZeroClickApp(None)
    qtbot.addWidget(app_previo)
    app_previo.show()
    app_previo.splitter.setSizes([0, 2000])
    estado_colapsado = app_previo.splitter.saveState()

    settings = QSettings()
    settings.setValue("splitter_estado", estado_colapsado)
    settings.sync()
    try:
        app = ZeroClickApp(None)
        qtbot.addWidget(app)
        app.show()

        tamanos = app.splitter.sizes()
        assert tamanos[0] > 0
        assert tamanos[1] >= 3 * tamanos[0]
    finally:
        settings.remove("splitter_estado")
        settings.sync()

"""Tests de integración para el botón Procesar Lote (Sprint 06)."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidgetItem, QMessageBox
from pytestqt.qtbot import QtBot

from view.app import ZeroClickApp


def test_qsettings_esta_aislado_de_las_preferencias_reales(qtbot: QtBot):
    """AUDIT_11 / DEFECTO-02: guarda de regresión del aislamiento de conftest.py.

    Sin él, ZeroClickApp lee la preferencia `carpeta_salida` real del usuario y
    `_procesar_lote()` termina haciendo mkdir fuera de tmp_path (verificado con
    un canario durante la auditoría). Si alguien retira la fixture, este test
    falla en vez de que la suite ensucie la máquina en silencio."""
    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    ruta_settings = Path(app._settings.fileName())

    assert "Preferences" not in ruta_settings.parts, (
        f"QSettings apunta a las preferencias reales del usuario: {ruta_settings}"
    )
    assert app.carpeta_salida is None, (
        "la app arrancó con una carpeta de salida heredada del entorno real"
    )


def test_procesar_lote_sin_fotos_avisa_y_no_arranca_hilo(qtbot: QtBot, monkeypatch):
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a))

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    app._procesar_lote()

    assert len(avisos) == 1
    assert app.btn_procesar.isEnabled()


def test_procesar_lote_ejecuta_en_hilo_y_reporta_resultado(qtbot: QtBot, tmp_path, monkeypatch):
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a))

    llamadas = []

    def _ejecutar_lote_falso(trabajos, tamano, darktable_cli, al_completar=None):
        for entrada, _salida, _look in trabajos:
            llamadas.append(entrada)
            if al_completar is not None:
                al_completar(entrada, True, "ok")
        return len(trabajos), 0

    monkeypatch.setattr("model.orquestador.ejecutar_lote", _ejecutar_lote_falso)

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    item = QListWidgetItem("foto.jpg")
    item.setData(Qt.ItemDataRole.UserRole, str(foto))
    app.selector.lista_fotos.addItem(item)

    # _procesar_lote lanza ejecutar_lote en un hilo aparte y bloquea aqui vía
    # dialogo.exec(); el hilo emite _lote_terminado, que su slot conectado
    # cierra con accept() — así exec() retorna sin necesitar waitSignal.
    app._procesar_lote()

    assert llamadas == [foto]
    assert len(avisos) == 1
    assert app.btn_procesar.isEnabled()
    assert app._dialogo_lote is None


def test_procesar_lote_usa_carpeta_de_salida_elegida(qtbot: QtBot, tmp_path, monkeypatch):
    """SPEC-S08-G05: sin elegir carpeta, usa el default; si se eligió una
    (simulado sin abrir el QFileDialog real), la usa en vez de DIR_SALIDA."""
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)

    llamadas = []

    def _ejecutar_lote_falso(trabajos, tamano, darktable_cli, al_completar=None):
        llamadas.append(trabajos)
        for entrada, _salida, _look in trabajos:
            if al_completar is not None:
                al_completar(entrada, True, "ok")
        return len(trabajos), 0

    monkeypatch.setattr("model.orquestador.ejecutar_lote", _ejecutar_lote_falso)

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    carpeta_custom = tmp_path / "mi_salida"
    carpeta_custom.mkdir()
    app.carpeta_salida = carpeta_custom

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    item = QListWidgetItem("foto.jpg")
    item.setData(Qt.ItemDataRole.UserRole, str(foto))
    app.selector.lista_fotos.addItem(item)

    app._procesar_lote()

    trabajos_usados = llamadas[0]
    assert trabajos_usados[0][1].parent == carpeta_custom


def test_procesar_lote_usa_resolucion_seleccionada(qtbot: QtBot, tmp_path, monkeypatch):
    """SPEC-S08-G06: el combo de resolución controla el Tamano pasado a
    ejecutar_lote(), en vez de SOCIAL fijo."""
    from model.orquestador import COMPLETO

    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)

    llamadas = []

    def _ejecutar_lote_falso(trabajos, tamano, darktable_cli, al_completar=None):
        llamadas.append(tamano)
        for entrada, _salida, _look in trabajos:
            if al_completar is not None:
                al_completar(entrada, True, "ok")
        return len(trabajos), 0

    monkeypatch.setattr("model.orquestador.ejecutar_lote", _ejecutar_lote_falso)

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    indice_completa = app.combo_resolucion.findData(COMPLETO)
    assert indice_completa != -1
    app.combo_resolucion.setCurrentIndex(indice_completa)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    item = QListWidgetItem("foto.jpg")
    item.setData(Qt.ItemDataRole.UserRole, str(foto))
    app.selector.lista_fotos.addItem(item)

    app._procesar_lote()

    assert llamadas[0] is COMPLETO

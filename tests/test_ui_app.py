"""Tests de integración para el botón Procesar Lote (Sprint 06)."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidgetItem, QMessageBox
from pytestqt.qtbot import QtBot

from zeroclick.ui.app import ZeroClickApp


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

    monkeypatch.setattr("zeroclick.orquestador.ejecutar_lote", _ejecutar_lote_falso)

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

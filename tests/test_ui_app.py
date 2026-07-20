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


def test_combo_formato_usa_tif_no_tiff(qtbot: QtBot):
    """Guarda de regresión: darktable-cli reconoce '--out-ext tif' pero no
    'tiff' (con 'tiff' termina en código 0 sin escribir archivo — descartado en
    silencio, verificado contra el binario real). Si alguien "corrige" esto de
    vuelta a 'tiff' por intuición, este test debe fallar."""
    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    assert app.combo_formato.findData("tif") != -1
    assert app.combo_formato.findData("tiff") == -1


def test_exportar_foto_sin_seleccion_avisa_y_no_arranca_hilo(qtbot: QtBot, monkeypatch):
    """SPEC-S08-G04: sin una foto seleccionada, avisa y no llama a procesar_imagen."""
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a))

    llamadas = []
    monkeypatch.setattr("model.orquestador.procesar_imagen",
                         lambda *a, **k: llamadas.append(a))

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)

    app._exportar_foto_actual()

    assert len(avisos) == 1
    assert not llamadas
    assert app.btn_exportar_foto.isEnabled()


def test_exportar_foto_actual_usa_procesar_imagen_no_ejecutar_lote(
    qtbot: QtBot, tmp_path, monkeypatch
):
    """SPEC-S08-G04: exportar la foto seleccionada llama procesar_imagen() directo,
    sin pasar por ejecutar_lote — no hace falta cargar/seleccionar todo un lote."""
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)

    llamadas_individual = []
    llamadas_lote = []

    def _procesar_imagen_falso(entrada, salida, look, hilos_omp, tamano, darktable_cli):
        llamadas_individual.append((entrada, salida, look, tamano))
        salida.write_bytes(b"resultado")
        return entrada, True, salida.name

    def _ejecutar_lote_falso(*args, **kwargs):
        llamadas_lote.append(args)
        return 0, 0

    monkeypatch.setattr("model.orquestador.procesar_imagen", _procesar_imagen_falso)
    monkeypatch.setattr("model.orquestador.ejecutar_lote", _ejecutar_lote_falso)

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)
    app.carpeta_salida = tmp_path

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    item = QListWidgetItem("foto.jpg")
    item.setData(Qt.ItemDataRole.UserRole, str(foto))
    app.selector.lista_fotos.addItem(item)
    item.setSelected(True)

    with qtbot.waitSignal(app._foto_exportada, timeout=2000):
        app._exportar_foto_actual()

    assert len(llamadas_individual) == 1
    assert not llamadas_lote
    assert app.btn_exportar_foto.isEnabled()


def test_exportar_foto_usa_formato_seleccionado(qtbot: QtBot, tmp_path, monkeypatch):
    """SPEC-S08-G04: el combo de formato controla el Tamano.formato pasado a
    procesar_imagen() y la extensión del archivo de salida."""
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)

    llamadas = []

    def _procesar_imagen_falso(entrada, salida, look, hilos_omp, tamano, darktable_cli):
        llamadas.append((salida, tamano))
        salida.write_bytes(b"resultado")
        return entrada, True, salida.name

    monkeypatch.setattr("model.orquestador.procesar_imagen", _procesar_imagen_falso)

    app = ZeroClickApp(dt_cli=Path("/dummy/darktable-cli"))
    qtbot.addWidget(app)
    app.carpeta_salida = tmp_path

    indice_png = app.combo_formato.findData("png")
    assert indice_png != -1
    app.combo_formato.setCurrentIndex(indice_png)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    item = QListWidgetItem("foto.jpg")
    item.setData(Qt.ItemDataRole.UserRole, str(foto))
    app.selector.lista_fotos.addItem(item)
    item.setSelected(True)

    with qtbot.waitSignal(app._foto_exportada, timeout=2000):
        app._exportar_foto_actual()

    salida, tamano = llamadas[0]
    assert tamano.formato == "png"
    assert salida.suffix == ".png"

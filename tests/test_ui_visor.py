"""Tests para el visor comparativo (SPEC-S04-C3)."""

from pathlib import Path

from PySide6.QtGui import QColor, QPixmap
from pytestqt.qtbot import QtBot

from controller.motor_previews import ColaPreviews
from model.orquestador import Look
from view.visor import VisorComparativo


def _mock_look(tmp_path: Path) -> Look:
    """Look con XMPs en tmp_path — nunca contra src/assets/presets/ real:
    look_escena("natural") resuelve ahí y estos tests, al escribir XMP falsos,
    corrompían los presets reales del proyecto en cada corrida (ver
    PLANNING_04, hallazgo colateral)."""
    xmp = tmp_path / "dummy.xmp"
    xmp.write_bytes(b"xmp_content")
    return Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)


def test_visor_instantiation(qtbot: QtBot):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    assert visor.lbl_imagen is not None
    assert visor.lbl_original is not None
    assert visor.lbl_estado.text() == "Esperando selección..."
    cola.apagar()


def test_visor_carga_original_sincronicamente(qtbot: QtBot, tmp_path: Path):
    """El panel Original se llena directo del archivo fuente, sin pasar por
    darktable — solo la Editada depende de la ColaPreviews async."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.jpg"
    pix = QPixmap(10, 10)
    pix.fill(QColor("red"))
    pix.save(str(foto), "JPG")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert not visor.lbl_original.pixmap().isNull()
    cola.apagar()


def test_visor_original_no_decodificable_muestra_aviso(qtbot: QtBot, tmp_path: Path):
    """Un RAW real (CR2/NEF/...) no lo decodifica QPixmap: se avisa en vez de
    dejar una imagen rota en el panel Original."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.cr2"
    foto.write_bytes(b"esto no es un jpeg valido")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert "no disponible" in visor.lbl_original.text().lower()
    cola.apagar()


def test_visor_solicita_preview(qtbot: QtBot, tmp_path: Path):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    # Simular una foto y un look
    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")

    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert "Generando preview" in visor.lbl_estado.text()
    cola.apagar()


def test_visor_muestra_modulos_del_look_al_generar_preview(qtbot: QtBot, tmp_path: Path):
    """SPEC-S08-G02: la lista de modulos se calcula al instante desde el Look,
    sin esperar a que darktable termine (Planning 04, D2)."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")

    xmp = tmp_path / "oceano.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="oceano", etiqueta="Oceano", xmp_raw=xmp, xmp_jpg=xmp)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert "Eliminación de neblina" in visor.lbl_estado.text()
    cola.apagar()


def test_visor_barra_de_progreso_indeterminada_mientras_genera(qtbot: QtBot, tmp_path: Path):
    """SPEC-S08-G02 / Planning 04 D2: indicador honesto, nunca un % fabricado
    (darktable-cli no da progreso incremental real — ver el spike del planning)."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    assert visor.barra_progreso.minimum() == 0
    assert visor.barra_progreso.maximum() == 0  # rango (0,0) = Qt "busy mode"
    cola.apagar()


def test_visor_barra_de_progreso_se_detiene_al_completar(qtbot: QtBot, tmp_path: Path):
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    foto = tmp_path / "foto.jpg"
    foto.write_bytes(b"data")
    look = _mock_look(tmp_path)

    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)
    assert visor.barra_progreso.maximum() == 0  # indeterminada mientras genera

    visor._al_completar_preview(True, str(foto))

    assert visor.barra_progreso.maximum() != 0  # vuelve a modo determinado
    cola.apagar()


def test_visor_labels_de_imagen_no_empujan_el_layout(qtbot: QtBot):
    """H-04: SizePolicy.Ignored evita que el pixmap fuerce el tamaño de la
    ventana (causa raíz del desborde documentada en Planning 05)."""
    from PySide6.QtWidgets import QSizePolicy

    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    for lbl in (visor.lbl_original, visor.lbl_imagen):
        assert lbl.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Ignored
        assert lbl.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Ignored
    cola.apagar()


def test_visor_panel_tiene_minimo_razonable(qtbot: QtBot):
    """H-04: un piso evita que el panel colapse a 0px, pero ya no un tamaño
    fijo de 720 (eso era la causa raíz del desborde en pantallas de 13")."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    for lbl in (visor.lbl_original, visor.lbl_imagen):
        assert 0 < lbl.minimumSize().width() <= 300
        assert 0 < lbl.minimumSize().height() <= 300
    cola.apagar()


def test_visor_paneles_crecen_con_la_ventana(qtbot: QtBot, tmp_path: Path):
    """Bug real detectado en verificación visual (Planning 05, H-04): sin
    Expanding en el contenedor de cada panel (`columna` dentro de _panel()),
    el QLabel de imagen se queda en su tamaño mínimo aunque la ventana crezca
    — el espacio sobrante queda como relleno en vez de dárselo a la imagen."""
    from PySide6.QtWidgets import QApplication

    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)
    visor.show()

    foto = tmp_path / "foto.jpg"
    pix = QPixmap(400, 200)
    pix.fill(QColor("blue"))
    pix.save(str(foto), "JPG")
    look = _mock_look(tmp_path)
    visor.cargar_preview(foto, look, dt_cli=Path("/dummy/darktable-cli"), dir_cache=tmp_path)

    visor.resize(300, 300)
    QApplication.processEvents()
    chico = visor.lbl_original.size()

    visor.resize(1200, 900)
    QApplication.processEvents()
    grande = visor.lbl_original.size()

    assert grande.width() > chico.width()
    assert grande.height() > chico.height()
    cola.apagar()


def test_visor_preview_reescala_al_redimensionar_el_label(qtbot: QtBot):
    """H-04: la imagen sigue el tamaño real del label (KeepAspectRatio), no
    un valor fijo — verifica la causa raíz del desborde documentada en
    Planning 05 (TAMANO_PANEL=720 duplicado por 2 paneles). Se prueba
    _LabelEscalable aislado (sin layout padre) para que el resize() del test
    sea determinista y no dependa del ciclo de eventos de Qt."""
    from PySide6.QtWidgets import QApplication

    from view.visor import _LabelEscalable

    lbl = _LabelEscalable()
    qtbot.addWidget(lbl)
    lbl.show()  # resizeEvent solo se entrega a widgets mostrados (verificado
    # empíricamente: sin show(), size() cambia pero el evento nunca se dispara)

    pix = QPixmap(400, 200)  # apaisada 2:1
    pix.fill(QColor("blue"))
    lbl.set_pixmap_original(pix)

    lbl.resize(250, 250)
    QApplication.processEvents()  # el QResizeEvent se entrega vía la cola de eventos
    chico = lbl.pixmap()
    assert chico.width() <= 250
    assert chico.height() <= 250

    lbl.resize(500, 500)
    QApplication.processEvents()
    grande = lbl.pixmap()
    assert grande.width() > chico.width()


def test_visor_preview_editada_guarda_pixmap_de_origen_sin_degradar(
    qtbot: QtBot, tmp_path: Path
):
    """H-04: el panel Editada usa el mismo mecanismo que Original — guarda el
    pixmap a resolución de origen (no uno ya reducido), para que reescalados
    sucesivos no acumulen pérdida de calidad."""
    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)

    salida = tmp_path / "editada.jpg"
    pix = QPixmap(400, 200)
    pix.fill(QColor("green"))
    pix.save(str(salida), "JPG")

    visor._al_completar_preview(True, str(salida))

    original_guardado = visor.lbl_imagen._pixmap_original
    assert original_guardado is not None
    assert original_guardado.width() == 400
    assert original_guardado.height() == 200
    cola.apagar()


def test_visor_paneles_absorben_el_alto_sobrante(qtbot: QtBot):
    """SPEC-S10-I01: causa raíz medida de DIF-05-02 (Planning 06, spike en
    pantalla real) — sin stretch en la fila de paneles ni en el label de
    imagen dentro de cada columna, el layout deja la mayor parte del alto
    como relleno vacío (medido: solo 41% del alto de ventana llegaba a la
    imagen). Con el stretch correcto el spike midió 80%; se exige aquí un
    piso más laxo (70%) para dejar margen al chrome real (título/barra/
    títulos de columna)."""
    from PySide6.QtWidgets import QApplication

    cola = ColaPreviews(workers=1)
    visor = VisorComparativo(cola)
    qtbot.addWidget(visor)
    visor.show()
    visor.resize(900, 700)
    QApplication.processEvents()

    assert visor.lbl_original.height() >= 0.7 * visor.height()
    assert visor.lbl_imagen.height() >= 0.7 * visor.height()
    cola.apagar()

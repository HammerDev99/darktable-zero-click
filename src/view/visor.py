"""Visor comparativo para ver fotos antes y después o con el look aplicado."""

from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget

from controller.motor_previews import ColaPreviews
from model.orquestador import Look, modulos_de_look
from utils.resultado import Success

TAMANO_PANEL = 720


def _panel(titulo: str) -> tuple[QWidget, QLabel, QLabel]:
    """Columna con título + QLabel de imagen. Devuelve (columna, lbl_titulo, lbl_imagen)."""
    columna = QWidget()
    layout = QVBoxLayout(columna)
    lbl_titulo = QLabel(titulo)
    lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl_imagen = QLabel()
    lbl_imagen.setAlignment(Qt.AlignmentFlag.AlignCenter)
    layout.addWidget(lbl_titulo)
    layout.addWidget(lbl_imagen)
    return columna, lbl_titulo, lbl_imagen


class VisorComparativo(QWidget):
    """Muestra la foto original junto a la editada, e integra la ColaPreviews."""

    _preview_listo = Signal(bool, str)  # (exito, ruta_o_error)

    def __init__(self, cola: ColaPreviews):
        super().__init__()
        self.cola = cola

        layout = QVBoxLayout(self)
        self.lbl_estado = QLabel("Esperando selección...")
        self.lbl_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_estado.setWordWrap(True)  # la lista de módulos puede ser larga
        layout.addWidget(self.lbl_estado)

        # Indicador honesto de avance: darktable-cli no expone progreso real
        # incremental (verificado en el spike de Planning 04, D2), así que en
        # vez de un % fabricado se usa el modo "busy" de Qt (rango 0,0)
        # mientras se genera, y se vuelve a modo determinado al terminar.
        self.barra_progreso = QProgressBar()
        self.barra_progreso.setTextVisible(False)
        self.barra_progreso.setRange(0, 1)
        self.barra_progreso.setValue(1)
        layout.addWidget(self.barra_progreso)

        layout_paneles = QHBoxLayout()
        columna_original, _, self.lbl_original = _panel("Original")
        columna_editada, _, self.lbl_imagen = _panel("Editada")
        layout_paneles.addWidget(columna_original)
        layout_paneles.addWidget(columna_editada)
        layout.addLayout(layout_paneles)

        self._preview_listo.connect(self._al_completar_preview)
        self._futuro_actual: Future | None = None

    def cargar_preview(self, foto: Path, look: Look, dt_cli: Path, dir_cache: Path):
        """Muestra la original de inmediato y encola la generación del preview editado."""
        modulos = modulos_de_look(look, foto)
        if modulos:
            self.lbl_estado.setText("Generando preview... (" + ", ".join(modulos) + ")")
        else:
            self.lbl_estado.setText("Generando preview...")
        self.lbl_imagen.clear()
        self.barra_progreso.setRange(0, 0)  # modo "busy": sin % fabricado
        self._cargar_original(foto)

        # Encolar y registrar callback
        futuro = self.cola.encolar(foto, look, dt_cli, dir_cache)
        self._futuro_actual = futuro
        
        def callback(fut: Future):
            if not fut.cancelled() and fut == self._futuro_actual:
                try:
                    res = fut.result()
                    if isinstance(res, Success):
                        self._preview_listo.emit(True, str(res.valor))
                    else:
                        self._preview_listo.emit(False, str(res.error))
                except Exception as e:
                    self._preview_listo.emit(False, str(e))
                
        futuro.add_done_callback(callback)

    def _cargar_original(self, foto: Path):
        """Carga la foto fuente directo del archivo, sin pasar por darktable."""
        pixmap = QPixmap(str(foto))
        if pixmap.isNull():
            self.lbl_original.setText("Vista previa no disponible")
        else:
            self.lbl_original.setPixmap(
                pixmap.scaled(TAMANO_PANEL, TAMANO_PANEL, Qt.AspectRatioMode.KeepAspectRatio)
            )

    def _al_completar_preview(self, exito: bool, msj: str):
        self.barra_progreso.setRange(0, 1)
        self.barra_progreso.setValue(1)
        if exito:
            ruta = Path(msj)
            self.lbl_estado.setText(f"Listo: {ruta.name}")
            pixmap = QPixmap(msj)
            self.lbl_imagen.setPixmap(
                pixmap.scaled(TAMANO_PANEL, TAMANO_PANEL, Qt.AspectRatioMode.KeepAspectRatio)
            )
        else:
            self.lbl_estado.setText(f"Error: {msj}")

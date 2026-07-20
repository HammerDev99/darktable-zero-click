"""Visor comparativo para ver fotos antes y después o con el look aplicado."""

from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from controller.motor_previews import ColaPreviews
from model.orquestador import Look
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
        layout.addWidget(self.lbl_estado)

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
        self.lbl_estado.setText("Generando preview...")
        self.lbl_imagen.clear()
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
        if exito:
            ruta = Path(msj)
            self.lbl_estado.setText(f"Listo: {ruta.name}")
            pixmap = QPixmap(msj)
            self.lbl_imagen.setPixmap(
                pixmap.scaled(TAMANO_PANEL, TAMANO_PANEL, Qt.AspectRatioMode.KeepAspectRatio)
            )
        else:
            self.lbl_estado.setText(f"Error: {msj}")

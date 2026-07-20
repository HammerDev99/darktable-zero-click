"""Visor comparativo para ver fotos antes y después o con el look aplicado."""

from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from zeroclick.motor_previews import ColaPreviews
from zeroclick.orquestador import Look
from zeroclick.resultado import Failure, Success


class VisorComparativo(QWidget):
    """Muestra la imagen procesada e integra la ColaPreviews."""
    
    _preview_listo = Signal(bool, str)  # (exito, ruta_o_error)

    def __init__(self, cola: ColaPreviews):
        super().__init__()
        self.cola = cola
        
        layout = QVBoxLayout(self)
        self.lbl_estado = QLabel("Esperando selección...")
        self.lbl_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_imagen = QLabel()
        self.lbl_imagen.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout.addWidget(self.lbl_estado)
        layout.addWidget(self.lbl_imagen)
        
        self._preview_listo.connect(self._al_completar_preview)
        self._futuro_actual: Future | None = None
        
    def cargar_preview(self, foto: Path, look: Look, dt_cli: Path, dir_cache: Path):
        """Encola la generación de un preview."""
        self.lbl_estado.setText("Generando preview...")
        self.lbl_imagen.clear()
        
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
        
    def _al_completar_preview(self, exito: bool, msj: str):
        if exito:
            ruta = Path(msj)
            self.lbl_estado.setText(f"Listo: {ruta.name}")
            pixmap = QPixmap(msj)
            self.lbl_imagen.setPixmap(pixmap.scaled(720, 720, Qt.AspectRatioMode.KeepAspectRatio))
        else:
            self.lbl_estado.setText(f"Error: {msj}")

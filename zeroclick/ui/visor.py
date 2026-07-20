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
    
    _preview_listo = Signal(object)  # Despacha el Result al hilo principal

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
                self._preview_listo.emit(fut.result())
                
        futuro.add_done_callback(callback)
        
    def _al_completar_preview(self, resultado):
        if isinstance(resultado, Success):
            self.lbl_estado.setText(f"Listo: {resultado.valor.name}")
            pixmap = QPixmap(str(resultado.valor))
            self.lbl_imagen.setPixmap(pixmap.scaled(720, 720, Qt.AspectRatioMode.KeepAspectRatio))
        elif isinstance(resultado, Failure):
            self.lbl_estado.setText(f"Error: {resultado.error}")

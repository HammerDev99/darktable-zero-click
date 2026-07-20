"""Widget/Diálogo para mostrar el progreso de un lote."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QProgressBar, QVBoxLayout


class DialogoProgreso(QDialog):
    """Diálogo modal que muestra una barra de progreso mientras se procesa un lote."""
    
    def __init__(self, total_fotos: int, parent=None):
        super().__init__(parent)
        self.total = total_fotos
        self.procesadas = 0
        
        self.setWindowTitle("Procesando lote...")
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        self.lbl_estado = QLabel(f"Procesando {self.procesadas} de {self.total}...")
        self.lbl_estado.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.barra_progreso = QProgressBar()
        self.barra_progreso.setMinimum(0)
        self.barra_progreso.setMaximum(self.total)
        self.barra_progreso.setValue(0)
        
        layout.addWidget(self.lbl_estado)
        layout.addWidget(self.barra_progreso)
        
    def foto_procesada(self, exito: bool, mensaje: str):
        """Actualiza la barra al completar una foto (haya sido exito o error).

        Recibe primitivos, no Result[T,E]: esta llamada llega vía Signal desde
        el hilo de procesamiento, y PySide6 no marshalea tipos Python
        customizados entre hilos (ver SPRINT_06)."""
        self.procesadas += 1
        self.barra_progreso.setValue(self.procesadas)
        
        if self.procesadas >= self.total:
            self.lbl_estado.setText("¡Proceso completado!")
        else:
            self.lbl_estado.setText(f"Procesando {self.procesadas} de {self.total}...")

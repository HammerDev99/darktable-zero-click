"""Módulo principal de la aplicación."""

from PySide6.QtWidgets import QMainWindow


class ZeroClickApp(QMainWindow):
    """Ventana principal de Zero-Click."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Zero-Click")

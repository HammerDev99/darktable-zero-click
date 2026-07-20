"""Módulo principal de la aplicación."""

from PySide6.QtWidgets import QMainWindow


class ZeroClickApp(QMainWindow):
    """Ventana principal de Zero-Click."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Zero-Click")
        
        # Central widget and layout
        from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

        from zeroclick.motor_previews import ColaPreviews
        from zeroclick.ui.panel_looks import PanelLooks
        from zeroclick.ui.selector import SelectorFotos
        from zeroclick.ui.visor import VisorComparativo
        
        central = QWidget()
        self.setCentralWidget(central)
        
        layout_principal = QHBoxLayout(central)
        
        # Left panel: Selector and PanelLooks
        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)
        
        self.selector = SelectorFotos()
        self.panel_looks = PanelLooks()
        self.btn_procesar = QPushButton("Procesar lote")
        
        layout_izq.addWidget(self.selector)
        layout_izq.addWidget(self.panel_looks)
        layout_izq.addWidget(self.btn_procesar)
        
        # Right panel: Visor
        self.cola_previews = ColaPreviews(workers=1)
        self.visor = VisorComparativo(self.cola_previews)
        
        layout_principal.addWidget(panel_izq, 1)
        layout_principal.addWidget(self.visor, 2)
        
        self.resize(1000, 700)

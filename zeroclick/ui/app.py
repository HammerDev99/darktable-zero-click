"""Módulo principal de la aplicación."""

from PySide6.QtWidgets import QMainWindow


class ZeroClickApp(QMainWindow):
    """Ventana principal de Zero-Click."""
    
    def __init__(self, dt_cli):
        super().__init__()
        self.dt_cli = dt_cli
        import tempfile
        from pathlib import Path
        self.cache_dir = Path(tempfile.gettempdir()) / "zeroclick_cache"
        self.cache_dir.mkdir(exist_ok=True)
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
        
        # Conectar señales
        self.selector.btn_abrir.clicked.connect(self._abrir_carpeta)
        self.selector.lista_fotos.itemSelectionChanged.connect(self._foto_seleccionada)
        
    def _foto_seleccionada(self):
        items = self.selector.lista_fotos.selectedItems()
        if not items:
            return
        
        from PySide6.QtCore import Qt
        from pathlib import Path
        
        # Get path from item data
        path_str = items[0].data(Qt.ItemDataRole.UserRole)
        if not path_str:
            return
            
        foto = Path(path_str)
        # Use first look from panel for now
        look = self.panel_looks.looks[0]
        
        self.visor.cargar_preview(foto, look, self.dt_cli, self.cache_dir)
        
    def _abrir_carpeta(self):
        from PySide6.QtWidgets import QFileDialog
        from pathlib import Path
        directorio = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta")
        if directorio:
            self.selector.cargar_directorio(Path(directorio))

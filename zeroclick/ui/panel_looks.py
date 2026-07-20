"""Panel visual para seleccionar Escenas y Películas."""

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QTabWidget, QVBoxLayout, QWidget

from zeroclick.peliculas import listar_peliculas
from zeroclick.presets import PRESETS


class PanelLooks(QWidget):
    """Widget con pestañas para elegir el Look (Escena o Película)."""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        
        self.tab_escenas = QWidget()
        self.tab_peliculas = QWidget()
        
        self.tabs.addTab(self.tab_escenas, "Escenas")
        self.tabs.addTab(self.tab_peliculas, "Películas")
        
        layout.addWidget(self.tabs)
        
        self.lista_escenas = QListWidget()
        layout_escenas = QVBoxLayout(self.tab_escenas)
        layout_escenas.addWidget(self.lista_escenas)
        
        self.lista_peliculas = QListWidget()
        layout_peliculas = QVBoxLayout(self.tab_peliculas)
        layout_peliculas.addWidget(self.lista_peliculas)
        
        self._poblar_escenas()
        self._poblar_peliculas()
        
    def _poblar_escenas(self):
        for slug, escena in PRESETS.items():
            # El Qt.UserRole es 32
            item = QListWidgetItem(f"{slug.capitalize()}: {escena.desc}")
            item.setData(32, slug)
            self.lista_escenas.addItem(item)
            
    def _poblar_peliculas(self):
        peliculas = listar_peliculas()
        for nombre, slug in peliculas.items():
            item = QListWidgetItem(nombre)
            item.setData(32, slug)
            self.lista_peliculas.addItem(item)
            
    def obtener_look_seleccionado(self):
        from zeroclick.orquestador import Look
        # 0 = Escenas, 1 = Películas
        idx = self.tabs.currentIndex()
        if idx == 0:
            items = self.lista_escenas.selectedItems()
            if items:
                escena = items[0].data(32)
                return Look(escena=escena, pelicula=None)
            return Look(escena="natural", pelicula=None)
        else:
            items = self.lista_peliculas.selectedItems()
            if items:
                pelicula = items[0].data(32)
                return Look(escena="natural", pelicula=pelicula)
            return Look(escena="natural", pelicula=None)

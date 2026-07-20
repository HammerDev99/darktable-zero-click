"""Módulo del selector de fotos."""

from pathlib import Path

from PySide6.QtWidgets import QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from zeroclick.orquestador import EXT_JPG, EXT_RAW, LADO_LARGO_REDES, dimensiones_jpg


class SelectorFotos(QWidget):
    """Widget para seleccionar y mostrar fotos."""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.btn_abrir = QPushButton("Abrir Carpeta")
        self.lista_fotos = QListWidget()
        layout.addWidget(self.btn_abrir)
        layout.addWidget(self.lista_fotos)

    def cargar_directorio(self, directorio: Path):
        """Carga las imágenes válidas del directorio en la lista."""
        self.lista_fotos.clear()
        extensiones = EXT_RAW | EXT_JPG
        archivos = sorted(f for f in directorio.iterdir()
                          if f.is_file() and f.suffix.lower() in extensiones)
        
        for arch in archivos:
            dims = None
            if arch.suffix.lower() in EXT_JPG:
                dims = dimensiones_jpg(arch)
            
            texto = f"{arch.name}"
            if dims:
                texto += f" ({dims[0]}x{dims[1]})"
                if max(dims) < LADO_LARGO_REDES:
                    texto += " [AVISO: Menor a objetivo social]"
            
            item = QListWidgetItem(texto)
            from PySide6.QtCore import Qt
            item.setData(Qt.ItemDataRole.UserRole, str(arch))
            self.lista_fotos.addItem(item)

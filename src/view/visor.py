"""Visor comparativo para ver fotos antes y después o con el look aplicado."""

from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QResizeEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from controller.motor_previews import ColaPreviews
from model.orquestador import Look, modulos_de_look
from utils.resultado import Success

# H-04 (Planning 05): antes TAMANO_PANEL=720 era el tamaño fijo de escalado,
# duplicado por los 2 paneles lado a lado — reventaba la ventana en una
# pantalla de 13" con cualquier foto vertical (causa raíz documentada en el
# spike de Planning 05). Ahora es solo un piso para que un panel no colapse
# a 0px; el tamaño real de la imagen lo decide _LabelEscalable en cada resize.
TAMANO_MINIMO_PANEL = 200


class _LabelEscalable(QLabel):
    """QLabel que reescala su propio pixmap al tamaño disponible en cada
    resize, preservando la proporción (KeepAspectRatio) y sin empujar el
    layout (SizePolicy.Ignored). Guarda siempre el pixmap de origen para
    reescalar desde ahí — nunca desde una versión ya reducida."""

    def __init__(self) -> None:
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.setMinimumSize(TAMANO_MINIMO_PANEL, TAMANO_MINIMO_PANEL)
        self._pixmap_original: QPixmap | None = None

    def set_pixmap_original(self, pixmap: QPixmap) -> None:
        self._pixmap_original = pixmap
        self._reescalar()

    def limpiar(self) -> None:
        self._pixmap_original = None
        self.clear()

    def mostrar_texto(self, texto: str) -> None:
        self._pixmap_original = None
        self.setText(texto)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._reescalar()

    def _reescalar(self) -> None:
        if self._pixmap_original is None or self._pixmap_original.isNull():
            return
        self.setPixmap(
            self._pixmap_original.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )


def _panel(titulo: str) -> tuple[QWidget, QLabel, _LabelEscalable]:
    """Columna con título + imagen escalable. Devuelve (columna, lbl_titulo, lbl_imagen)."""
    columna = QWidget()
    # SizePolicy.Ignored en lbl_imagen no basta: por defecto columna es
    # Preferred, y un widget Preferred no reclama el espacio sobrante ante
    # su padre (layout_paneles) — Qt lo deja como relleno en vez de dárselo
    # al hijo Ignored. Expanding aquí es lo que propaga el reclamo de
    # espacio hacia arriba (bug real detectado en verificación visual,
    # Planning 05 H-04).
    columna.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout = QVBoxLayout(columna)
    lbl_titulo = QLabel(titulo)
    lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl_imagen = _LabelEscalable()
    layout.addWidget(lbl_titulo)
    layout.addWidget(lbl_imagen)
    # SPEC-S10-I01 (Planning 06, causa raíz medida de DIF-05-02): Expanding
    # en `columna` reclama el espacio sobrante ante el layout padre, pero
    # dentro de esta columna el QVBoxLayout no lo repartía a lbl_imagen sin
    # un stretch explícito — quedaba como relleno vacío bajo el título. El
    # spike midió que esto solo, sumado al de VisorComparativo, recupera el
    # área de imagen de ~41% a ~80% del alto de la ventana.
    layout.setStretch(layout.indexOf(lbl_imagen), 1)
    return columna, lbl_titulo, lbl_imagen


class VisorComparativo(QWidget):
    """Muestra la foto original junto a la editada, e integra la ColaPreviews.

    Contrato público estable (SPEC-S10-I03, Planning 06): el único punto de
    entrada que un llamador externo necesita es `cargar_preview(foto, look,
    dt_cli, dir_cache)` — dispara la carga síncrona del original y encola la
    generación async del editado, sin devolver nada; el resultado se refleja
    en la propia UI del visor. `lbl_original`/`lbl_imagen` (la superficie de
    imagen, hoy `_LabelEscalable`) son detalle interno — ningún módulo fuera
    de este archivo debe tocarlos directamente (congelado con
    `tests/test_arquitectura.py`). Esto es a propósito: deja la puerta
    abierta para que una futura Fase J (visor con zoom/pan, DIF-05-01)
    reemplace la superficie por `QGraphicsView`/`QGraphicsPixmapItem` sin
    tocar a `ZeroClickApp` — solo necesita seguir aceptando una carga de
    pixmap y notificar cuándo está lista, que es lo que ya hace por dentro.

    El contrato completo que `ZeroClickApp` asume (auditoría Sprint 10,
    architect) tiene dos partes más, además de `cargar_preview`: (1) el
    constructor `VisorComparativo(cola: ColaPreviews)` — cambiar esta firma
    sí requeriría tocar el único call-site (`view/app.py`); (2) que la clase
    siga siendo un `QWidget` insertable directo en un layout/`QSplitter` con
    un `sizeHint`/`sizePolicy` razonable — `QGraphicsView` también lo es,
    así que es compatible, pero es parte de lo que Fase J debe preservar."""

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
        # SPEC-S10-I01: la fila de paneles absorbe el alto sobrante frente a
        # lbl_estado/barra_progreso (ver mismo razonamiento en _panel()).
        layout.setStretch(layout.indexOf(layout_paneles), 1)

        self._preview_listo.connect(self._al_completar_preview)
        self._futuro_actual: Future | None = None

    def cargar_preview(self, foto: Path, look: Look, dt_cli: Path, dir_cache: Path):
        """Muestra la original de inmediato y encola la generación del preview editado."""
        modulos = modulos_de_look(look, foto)
        if modulos:
            self.lbl_estado.setText("Generando preview... (" + ", ".join(modulos) + ")")
        else:
            self.lbl_estado.setText("Generando preview...")
        self.lbl_imagen.limpiar()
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
            self.lbl_original.mostrar_texto("Vista previa no disponible")
        else:
            self.lbl_original.set_pixmap_original(pixmap)

    def _al_completar_preview(self, exito: bool, msj: str):
        self.barra_progreso.setRange(0, 1)
        self.barra_progreso.setValue(1)
        if exito:
            ruta = Path(msj)
            self.lbl_estado.setText(f"Listo: {ruta.name}")
            self.lbl_imagen.set_pixmap_original(QPixmap(msj))
        else:
            self.lbl_estado.setText(f"Error: {msj}")

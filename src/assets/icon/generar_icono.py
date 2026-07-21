"""Genera el PNG maestro del icono de la app (Planning 05, H-02, D2).

Un solo PNG maestro (1024x1024) es la fuente de verdad, versionado en este
mismo directorio; el .icns es un artefacto derivado que se regenera en el
build (ver config/build_app.py), no se versiona. El icono se dibuja en
código -no en un editor externo- para que sea reproducible: cualquiera puede
regenerarlo corriendo este script.

Concepto elegido por el usuario (2026-07-21) entre 2 variantes mostradas:
anillo tipo obturador/lente partido en teal/naranja, referencia directa al
look "Teal Orange" propio del proyecto (model/luts_personalizados.py). La
variante descartada (anillo teal monocromo, "Apertura") queda documentada en
Planning 05 -no en código- para no dejar una rama muerta en el generador.

Uso:
    .venv/bin/python3 src/assets/icon/generar_icono.py
"""

from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QApplication

TAMANO = 1024
SALIDA = Path(__file__).resolve().parent / "zeroclick.png"

MARGEN = TAMANO * 0.06
RADIO_ESQUINA = TAMANO * 0.22


def _fondo(painter: QPainter) -> None:
    rect = painter.window().adjusted(int(MARGEN), int(MARGEN), -int(MARGEN), -int(MARGEN))
    gradiente = QLinearGradient(rect.topLeft(), rect.bottomRight())
    gradiente.setColorAt(0.0, QColor("#0b3142"))
    gradiente.setColorAt(1.0, QColor("#08181f"))
    painter.setBrush(gradiente)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(rect, RADIO_ESQUINA, RADIO_ESQUINA)


def dibujar_icono() -> QPixmap:
    """Anillo tipo obturador/lente de cámara, partido en teal/naranja sobre
    fondo oscuro degradado — referencia al look "Teal Orange" propio del
    proyecto."""
    pixmap = QPixmap(TAMANO, TAMANO)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    _fondo(painter)

    centro = painter.window().center()
    radio_exterior = TAMANO * 0.225
    radio_interior = TAMANO * 0.10
    ancho_pluma = TAMANO * 0.035

    rect_anillo = QRectF(
        centro.x() - radio_exterior, centro.y() - radio_exterior,
        radio_exterior * 2, radio_exterior * 2,
    )
    pluma_teal = QPen(QColor("#2ec4b6"), ancho_pluma)
    pluma_teal.setCapStyle(Qt.PenCapStyle.RoundCap)
    pluma_naranja = QPen(QColor("#e8734a"), ancho_pluma)
    pluma_naranja.setCapStyle(Qt.PenCapStyle.RoundCap)

    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(pluma_teal)
    painter.drawArc(rect_anillo, 90 * 16, 180 * 16)
    painter.setPen(pluma_naranja)
    painter.drawArc(rect_anillo, 270 * 16, 180 * 16)

    painter.setBrush(QColor("#e8f9f7"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(centro, radio_interior, radio_interior)

    painter.end()
    return pixmap


def main() -> Path:
    QApplication.instance() or QApplication([])
    pixmap = dibujar_icono()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    pixmap.save(str(SALIDA), "PNG")
    print(f"Icono generado en {SALIDA}")
    return SALIDA


if __name__ == "__main__":
    main()

"""Tests para el dialogo de progreso (SPEC-S04-C4)."""

from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot
from pathlib import Path
from typing import Callable

from zeroclick.ui.progreso import DialogoProgreso
from zeroclick.resultado import Success, Failure

def test_dialogo_instantiation(qtbot: QtBot):
    dialogo = DialogoProgreso(total_fotos=5)
    qtbot.addWidget(dialogo)
    
    assert dialogo.barra_progreso.maximum() == 5
    assert dialogo.barra_progreso.value() == 0
    assert dialogo.lbl_estado.text() == "Procesando 0 de 5..."

def test_dialogo_actualiza_progreso(qtbot: QtBot):
    dialogo = DialogoProgreso(total_fotos=5)
    qtbot.addWidget(dialogo)
    
    dialogo.foto_procesada(Success(Path("dummy.jpg")))
    assert dialogo.barra_progreso.value() == 1
    assert dialogo.lbl_estado.text() == "Procesando 1 de 5..."
    
    # Procesar 4 más
    for _ in range(4):
        dialogo.foto_procesada(Success(Path("dummy.jpg")))
        
    assert dialogo.barra_progreso.value() == 5
    assert dialogo.lbl_estado.text() == "¡Proceso completado!"

"""Módulo principal de la aplicación."""

import logging
import os
from pathlib import Path

from PySide6.QtCore import QByteArray, QRect, QSize, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QMainWindow

from utils.logging_config import NOMBRE_LOGGER
from utils.resultado import Failure, Result, Success

# SPEC-S10-I02: piso de ancho del panel de controles dentro del splitter —
# evita que un estado de QSettings corrupto o de otra pantalla lo colapse a
# un ancho inútil (misma lección que DIF-04-08).
ANCHO_MINIMO_PANEL_CONTROLES = 150

# Nombre canónico de la app (Planning 05, D1) — vive aquí porque es
# ZeroClickApp quien lo usa como setWindowTitle(); view/main.py lo importa
# para QApplication.setApplicationName/setApplicationDisplayName. Antes
# estaba duplicado como literal suelto en ambos archivos sin razón (a
# diferencia de la duplicación en config/build_app.py, que sí está
# justificada: ese script no puede depender de que src/ esté en sys.path).
NOMBRE_APP = "Darktable Zero Click"

# H-03 (Planning 05, D4): tamaño inicial = min(deseado, 90% de lo disponible)
# para que la ventana nunca se abra fuera de la pantalla, con un piso usable
# que quepa en un 11"-13" aunque el usuario la achique.
ANCHO_DESEADO = 1400
ALTO_DESEADO = 900
ANCHO_MINIMO = 1000
ALTO_MINIMO = 640


def _tamano_acotado(
    disponible: QRect, ancho_deseado: int, alto_deseado: int, factor: float = 0.9
) -> QSize:
    """Tamaño deseado, acotado al `factor` del área disponible de la pantalla."""
    return QSize(
        min(ancho_deseado, round(disponible.width() * factor)),
        min(alto_deseado, round(disponible.height() * factor)),
    )


class ZeroClickApp(QMainWindow):
    """Ventana principal de Zero-Click."""

    # (exito, mensaje) por cada foto terminada del lote — primitivos, no
    # Result[T,E]: la señal cruza del hilo de procesamiento al hilo de UI y
    # PySide6 no marshalea tipos Python customizados entre hilos (SPRINT_06).
    _progreso_foto = Signal(bool, str)
    _lote_terminado = Signal(int, int)
    _foto_exportada = Signal(bool, str)
    # SPEC-S09-H05 (DIF-04-11): excepcion no prevista dentro de tarea() en el
    # hilo de lote/exportar. No reemplaza las señales de arriba (esas son el
    # camino esperado de éxito/error de negocio) — esta es la red de
    # seguridad para que un fallo no documentado no muera en silencio.
    # (origen, mensaje) — origen "lote"|"exportar": lote y exportar son
    # operaciones independientes que pueden correr a la vez (ningún botón
    # deshabilita al otro), así que el handler necesita saber cuál falló
    # para no tocar el estado de la otra (DEFECTO real, auditoría Sprint 09).
    _error_inesperado = Signal(str, str)

    def __init__(self, dt_cli):
        super().__init__()
        self.dt_cli = dt_cli
        self._dialogo_lote = None
        import tempfile
        self.cache_dir = Path(tempfile.gettempdir()) / "zeroclick_cache"
        self.cache_dir.mkdir(exist_ok=True)
        self.setWindowTitle(NOMBRE_APP)

        # Carpeta de salida: None = usar DIR_SALIDA por defecto. Se restaura
        # de QSettings si el usuario ya eligio una en una sesion anterior —
        # validada (SPEC-S09-H05, DIF-04-08): si la borraron o ya no es
        # escribible entre sesiones, se ignora en vez de heredarla rota (el
        # fallo aparecia recien al procesar).
        from PySide6.QtCore import QSettings
        self._settings = QSettings("ZeroClick", "ZeroClick")
        carpeta_guardada = self._settings.value("carpeta_salida", None)
        self.carpeta_salida: Path | None = None
        if carpeta_guardada:
            ruta_guardada = Path(carpeta_guardada)
            if ruta_guardada.is_dir() and os.access(ruta_guardada, os.W_OK):
                self.carpeta_salida = ruta_guardada
            else:
                logging.getLogger(NOMBRE_LOGGER).warning(
                    f"Carpeta de salida guardada ya no es valida ({ruta_guardada}), "
                    "usando la de por defecto."
                )

        # Central widget: splitter ajustable (SPEC-S10-I02)
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QComboBox, QPushButton, QSplitter, QVBoxLayout, QWidget

        from controller.motor_previews import ColaPreviews
        from model.orquestador import COMPLETO, ETIQUETAS_FORMATO, SOCIAL
        from view.panel_looks import PanelLooks
        from view.selector import SelectorFotos
        from view.visor import VisorComparativo

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.setCentralWidget(self.splitter)

        # Left panel: Selector and PanelLooks
        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)

        self.selector = SelectorFotos()
        self.panel_looks = PanelLooks()

        self.combo_resolucion = QComboBox()
        self.combo_resolucion.addItem("Redes (1080×1920)", SOCIAL)
        self.combo_resolucion.addItem("Completa (resolución original)", COMPLETO)

        # SPEC-S10-I05 (DIF-05-04): ETIQUETAS_FORMATO es la unica fuente de
        # verdad (model/orquestador.py) — antes era una tripleta hardcodeada
        # aparte, en sync con FORMATOS_VALIDOS por casualidad, no por diseño.
        self.combo_formato = QComboBox()
        for formato, etiqueta in ETIQUETAS_FORMATO.items():
            self.combo_formato.addItem(etiqueta, formato)

        self.btn_carpeta_salida = QPushButton("Elegir carpeta de salida...")

        self.btn_exportar_foto = QPushButton("Exportar foto actual")
        self.btn_procesar = QPushButton("Procesar lote")

        layout_izq.addWidget(self.selector)
        layout_izq.addWidget(self.panel_looks)
        layout_izq.addWidget(self.combo_resolucion)
        layout_izq.addWidget(self.combo_formato)
        layout_izq.addWidget(self.btn_carpeta_salida)
        layout_izq.addWidget(self.btn_exportar_foto)
        layout_izq.addWidget(self.btn_procesar)
        
        # Right panel: Visor
        self.cola_previews = ColaPreviews(workers=1)
        self.visor = VisorComparativo(self.cola_previews)

        self.splitter.addWidget(panel_izq)
        self.splitter.addWidget(self.visor)
        # 1:3 (Planning 05, H-04: verificación visual mostró los paneles de
        # comparación demasiado chicos con 1:2) como proporción de referencia
        # para el reparto de espacio sobrante al redimensionar la ventana.
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 3)

        self.setMinimumSize(ANCHO_MINIMO, ALTO_MINIMO)
        self._ajustar_tamano_a_pantalla()
        self._restaurar_estado_splitter()
        self.splitter.splitterMoved.connect(self._guardar_estado_splitter)
        
        # Conectar señales
        self.selector.btn_abrir.clicked.connect(self._abrir_carpeta)
        self.selector.lista_fotos.itemSelectionChanged.connect(self._foto_seleccionada)
        
        self.panel_looks.lista_escenas.itemSelectionChanged.connect(self._foto_seleccionada)
        self.panel_looks.lista_peliculas.itemSelectionChanged.connect(self._foto_seleccionada)
        self.panel_looks.tabs.currentChanged.connect(self._foto_seleccionada)
        
        self.btn_procesar.clicked.connect(self._procesar_lote)
        self.btn_carpeta_salida.clicked.connect(self._elegir_carpeta_salida)
        self.btn_exportar_foto.clicked.connect(self._exportar_foto_actual)

        self._progreso_foto.connect(self._on_progreso_foto)
        self._lote_terminado.connect(self._on_lote_terminado)
        self._foto_exportada.connect(self._on_foto_exportada)
        self._error_inesperado.connect(self._on_error_inesperado)

    def _foto_seleccionada(self):
        items = self.selector.lista_fotos.selectedItems()
        if not items:
            return

        from PySide6.QtCore import Qt

        # Get path from item data
        path_str = items[0].data(Qt.ItemDataRole.UserRole)
        if not path_str:
            return
            
        foto = Path(path_str)
        look = self.panel_looks.obtener_look_seleccionado()
        
        self.visor.cargar_preview(foto, look, self.dt_cli, self.cache_dir)
        
    def _procesar_lote(self):
        import threading

        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QMessageBox

        from model.orquestador import DIR_SALIDA, ejecutar_lote
        from view.progreso import DialogoProgreso

        fotos = [Path(self.selector.lista_fotos.item(i).data(Qt.ItemDataRole.UserRole))
                 for i in range(self.selector.lista_fotos.count())]
        if not fotos:
            QMessageBox.information(
                self, "Sin fotos", "Abre una carpeta con fotos antes de procesar."
            )
            return

        look = self.panel_looks.obtener_look_seleccionado()
        tamano = self.combo_resolucion.currentData()
        carpeta_salida = self.carpeta_salida or DIR_SALIDA
        resultado = self._crear_carpeta_salida(carpeta_salida)
        if not self._mostrar_error_si_fallo(resultado, "No se pudo crear la carpeta de salida"):
            return
        trabajos = [(foto, carpeta_salida / f"{foto.stem}_{look.slug}.jpg", look)
                    for foto in fotos]

        self.btn_procesar.setEnabled(False)
        self._dialogo_lote = DialogoProgreso(total_fotos=len(trabajos), parent=self)

        def al_completar(entrada, exito, mensaje):
            self._progreso_foto.emit(exito, mensaje)

        def tarea():
            try:
                ok, errores = ejecutar_lote(
                    trabajos, tamano, self.dt_cli, al_completar=al_completar
                )
                self._lote_terminado.emit(ok, errores)
            except Exception as e:
                self._error_inesperado.emit("lote", f"Fallo inesperado procesando el lote:\n{e}")

        threading.Thread(target=tarea, daemon=True).start()
        self._dialogo_lote.exec()

    def _crear_carpeta_salida(self, carpeta: Path) -> Result[None, str]:
        """Intenta crear la carpeta de salida. SPEC-S10-I05, DIF-05-03:
        Result[T,E] en vez de bool + QMessageBox mezclados en la misma
        función — consistente con el patrón que ya usa detectar_darktable()
        (view/main.py): la función de negocio no decide cómo se presenta el
        error, eso lo hace el llamador (ver _mostrar_error_si_fallo).
        Origen: SPEC-S09-H05, DIF-04-07 — antes el OSError salía sin mensaje
        del slot de Qt (AUDIT_11 / security-scanner)."""
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            return Success(None)
        except OSError as e:
            return Failure(f"No se pudo crear ni acceder a:\n{carpeta}\n\n{e}")

    def _mostrar_error_si_fallo(self, resultado: Result[None, str], titulo: str) -> bool:
        """True si `resultado` es Success (nada que hacer); False y muestra
        el error si es Failure — para que el llamador pueda cortar temprano
        con `if not self._mostrar_error_si_fallo(...): return`. Helper
        compartido (SPEC-S10-I05, DIF-05-03) para no duplicar la
        presentación del error entre los call-sites."""
        from PySide6.QtWidgets import QMessageBox

        if isinstance(resultado, Failure):
            QMessageBox.critical(self, titulo, resultado.error)
            return False
        return True

    def _on_progreso_foto(self, exito: bool, mensaje: str):
        if self._dialogo_lote is not None:
            self._dialogo_lote.foto_procesada(exito, mensaje)

    def _on_error_inesperado(self, origen: str, mensaje: str):
        """SPEC-S09-H05, DIF-04-11: red de seguridad para una excepción no
        prevista dentro de tarea() en el hilo de lote/exportar — sin esto el
        hilo moría en silencio y el botón quedaba deshabilitado para siempre.

        `origen` distingue cuál operación falló: lote y exportar corren de
        forma independiente (ningún botón deshabilita al otro), así que un
        error de exportar no debe tocar el diálogo/botón del lote y
        viceversa — antes lo hacía (DEFECTO real, auditoría Sprint 09)."""
        from PySide6.QtWidgets import QMessageBox

        if origen == "lote":
            self.btn_procesar.setEnabled(True)
            if self._dialogo_lote is not None:
                self._dialogo_lote.reject()
                self._dialogo_lote = None
        else:
            self.btn_exportar_foto.setEnabled(True)
        QMessageBox.critical(self, "Error inesperado", mensaje)

    def _on_lote_terminado(self, ok: int, errores: int):
        from PySide6.QtWidgets import QMessageBox

        from model.orquestador import DIR_SALIDA

        self.btn_procesar.setEnabled(True)
        if self._dialogo_lote is not None:
            self._dialogo_lote.accept()
            self._dialogo_lote = None

        carpeta_salida = self.carpeta_salida or DIR_SALIDA
        QMessageBox.information(
            self, "Lote procesado",
            f"{ok} correctas, {errores} con error.\nSalida en: {carpeta_salida}"
        )

    def _exportar_foto_actual(self):
        """SPEC-S08-G04: exporta solo la foto seleccionada, sin pasar por
        ejecutar_lote — no hace falta cargar/seleccionar todo un lote."""
        import dataclasses
        import os
        import threading

        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QMessageBox

        from model.orquestador import DIR_SALIDA, procesar_imagen

        items = self.selector.lista_fotos.selectedItems()
        if not items:
            QMessageBox.information(
                self, "Sin foto seleccionada", "Selecciona una foto antes de exportar."
            )
            return

        foto = Path(items[0].data(Qt.ItemDataRole.UserRole))
        look = self.panel_looks.obtener_look_seleccionado()
        formato = self.combo_formato.currentData()
        tamano = dataclasses.replace(self.combo_resolucion.currentData(), formato=formato)

        carpeta_salida = self.carpeta_salida or DIR_SALIDA
        resultado = self._crear_carpeta_salida(carpeta_salida)
        if not self._mostrar_error_si_fallo(resultado, "No se pudo crear la carpeta de salida"):
            return
        salida = carpeta_salida / f"{foto.stem}_{look.slug}.{formato}"

        self.btn_exportar_foto.setEnabled(False)
        hilos_omp = os.cpu_count() or 4

        def tarea():
            try:
                _, exito, mensaje = procesar_imagen(
                    foto, salida, look, hilos_omp, tamano, self.dt_cli
                )
                self._foto_exportada.emit(exito, mensaje)
            except Exception as e:
                self._error_inesperado.emit(
                    "exportar", f"Fallo inesperado exportando la foto:\n{e}"
                )

        threading.Thread(target=tarea, daemon=True).start()

    def _on_foto_exportada(self, exito: bool, mensaje: str):
        from PySide6.QtWidgets import QMessageBox

        self.btn_exportar_foto.setEnabled(True)
        if exito:
            QMessageBox.information(self, "Foto exportada", mensaje)
        else:
            QMessageBox.warning(self, "Error al exportar", mensaje)

    def _elegir_carpeta_salida(self):
        from PySide6.QtWidgets import QFileDialog
        directorio = QFileDialog.getExistingDirectory(self, "Elegir carpeta de exportación")
        if directorio:
            self.carpeta_salida = Path(directorio)
            self._settings.setValue("carpeta_salida", str(self.carpeta_salida))

    def _abrir_carpeta(self):
        from PySide6.QtWidgets import QFileDialog
        directorio = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta")
        if directorio:
            self.selector.cargar_directorio(Path(directorio))

    def _ajustar_tamano_a_pantalla(self) -> None:
        """H-03: nunca abrir fuera de la pantalla — tamaño inicial acotado al
        90% del área disponible (descuenta menú/dock) y centrada. El backend
        `offscreen` de los tests reporta una pantalla falsa y no propaga size
        hints (ver Planning 05) — la verificación real es visual, en la
        máquina de 13"."""
        pantalla = QGuiApplication.primaryScreen()
        if pantalla is None:
            self.resize(ANCHO_DESEADO, ALTO_DESEADO)
            return
        disponible = pantalla.availableGeometry()
        self.resize(_tamano_acotado(disponible, ANCHO_DESEADO, ALTO_DESEADO))
        marco = self.frameGeometry()
        marco.moveCenter(disponible.center())
        self.move(marco.topLeft())

    def _restaurar_estado_splitter(self) -> None:
        """SPEC-S10-I02: restaura la posición del splitter desde QSettings,
        o usa la proporción 1:3 por defecto (setStretchFactor ya la fija
        para el reparto de espacio sobrante; setSizes fija el reparto
        inicial concreto). Valida el resultado — misma lección de
        DIF-04-08: un estado guardado corrupto, o que colapsa el panel de
        controles a un ancho inútil (p. ej. de otra pantalla), se ignora en
        vez de heredarlo roto."""
        ancho_total = sum(self.splitter.sizes()) or self.width()
        tamanos_defecto = [ancho_total // 4, ancho_total - ancho_total // 4]

        estado_guardado = self._settings.value("splitter_estado", None)
        logger = logging.getLogger(NOMBRE_LOGGER)

        if estado_guardado is None:
            self.splitter.setSizes(tamanos_defecto)
            return

        # Guard de tipo (auditoría Sprint 10, security-auditor): si el valor
        # guardado no es QByteArray/bytes (p. ej. el .plist/.ini se editó a
        # mano y quedó tipado como str), restoreState() lanza TypeError sin
        # capturar — crashea el arranque de la app antes de mostrar la
        # ventana, sin forma de recuperarse desde la UI.
        if not isinstance(estado_guardado, (QByteArray, bytes, bytearray)):
            logger.warning(
                "Estado de splitter guardado tiene un tipo inválido (%s), "
                "usando la proporción por defecto.", type(estado_guardado).__name__
            )
        elif not self.splitter.restoreState(estado_guardado):
            # Auditoría Sprint 10 (architect): antes esta rama (bytes con
            # forma correcta pero contenido corrupto/incompatible) no
            # logueaba nada, a diferencia de las otras dos ramas inválidas.
            logger.warning(
                "Estado de splitter guardado no se pudo restaurar (corrupto "
                "o incompatible), usando la proporción por defecto."
            )
        elif min(self.splitter.sizes()) < ANCHO_MINIMO_PANEL_CONTROLES:
            logger.warning(
                "Estado de splitter guardado colapsaba un panel, usando la "
                "proporción por defecto."
            )
        else:
            return  # restaurado con éxito, ningún panel colapsado

        self.splitter.setSizes(tamanos_defecto)

    def _guardar_estado_splitter(self) -> None:
        self._settings.setValue("splitter_estado", self.splitter.saveState())

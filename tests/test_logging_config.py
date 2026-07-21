"""Tests para el sistema de logs internos (SPEC-S08-G01).

Registra lo que el sistema hace en segundo plano (invocaciones de
darktable-cli, lotes, errores) sin depender de que alguien haya visto la
consola en el momento — ver Planning 04, D1."""

import logging
import logging.handlers
from pathlib import Path

from utils.logging_config import configurar_logging, obtener_dir_logs


def test_obtener_dir_logs_macos():
    ruta = obtener_dir_logs(sistema="Darwin")
    assert ruta == Path.home() / "Library" / "Logs" / "ZeroClick"


def test_obtener_dir_logs_windows():
    ruta = obtener_dir_logs(sistema="Windows")
    assert "ZeroClick" in str(ruta)


def test_obtener_dir_logs_linux_fallback():
    """Linux no tiene ruta oficial documentada todavia (como Windows en
    plataforma.py) — no debe reventar, solo devolver una ruta razonable."""
    ruta = obtener_dir_logs(sistema="Linux")
    assert "zeroclick" in str(ruta).lower()


def test_configurar_logging_crea_directorio_con_rotacion(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "utils.logging_config.obtener_dir_logs", lambda sistema=None: tmp_path / "logs"
    )
    logger = logging.getLogger("zeroclick")
    logger.handlers.clear()

    resultado = configurar_logging()

    assert (tmp_path / "logs").is_dir()
    assert resultado.name == "zeroclick"
    handlers_archivo = [
        h for h in resultado.handlers if isinstance(h, logging.handlers.RotatingFileHandler)
    ]
    assert len(handlers_archivo) == 1
    assert handlers_archivo[0].maxBytes == 5 * 1024 * 1024
    assert handlers_archivo[0].backupCount == 3


def test_configurar_logging_agrega_handler_de_consola(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "utils.logging_config.obtener_dir_logs", lambda sistema=None: tmp_path / "logs"
    )
    logger = logging.getLogger("zeroclick")
    logger.handlers.clear()

    resultado = configurar_logging()

    handlers_consola = [
        h for h in resultado.handlers
        if isinstance(h, logging.StreamHandler)
        and not isinstance(h, logging.handlers.RotatingFileHandler)
    ]
    assert len(handlers_consola) == 1


def test_configurar_logging_no_duplica_handlers_en_llamadas_repetidas(tmp_path, monkeypatch):
    """Llamar configurar_logging() mas de una vez (p. ej. en tests o en un
    re-arranque) no debe ir acumulando handlers duplicados."""
    monkeypatch.setattr(
        "utils.logging_config.obtener_dir_logs", lambda sistema=None: tmp_path / "logs"
    )
    logger = logging.getLogger("zeroclick")
    logger.handlers.clear()

    configurar_logging()
    total_tras_primera = len(logging.getLogger("zeroclick").handlers)
    configurar_logging()
    total_tras_segunda = len(logging.getLogger("zeroclick").handlers)

    assert total_tras_primera == total_tras_segunda


def test_configurar_logging_no_revienta_si_no_puede_crear_directorio(tmp_path, monkeypatch):
    """SPEC-S09-H05 (DIF-04-07): si el directorio de logs no se puede crear
    (permisos, disco lleno, ruta bloqueada), la app debe seguir arrancando
    con logging solo a consola en vez de crashear antes de mostrar la UI —
    configurar_logging() se llama antes de instanciar QApplication."""
    bloqueado = tmp_path / "bloqueado"
    bloqueado.write_text("esto es un archivo, no un directorio")
    monkeypatch.setattr(
        "utils.logging_config.obtener_dir_logs", lambda sistema=None: bloqueado / "logs"
    )
    logger = logging.getLogger("zeroclick")
    logger.handlers.clear()

    resultado = configurar_logging()  # no debe lanzar

    handlers_consola = [
        h for h in resultado.handlers
        if isinstance(h, logging.StreamHandler)
        and not isinstance(h, logging.handlers.RotatingFileHandler)
    ]
    assert len(handlers_consola) == 1
    handlers_archivo = [
        h for h in resultado.handlers if isinstance(h, logging.handlers.RotatingFileHandler)
    ]
    assert len(handlers_archivo) == 0


def test_configurar_logging_registra_el_arranque_de_sesion(tmp_path, monkeypatch):
    """AUDIT_11 / DEFECTO-03: el Planning 04 pedia registrar el arranque de la
    app. Sin una marca de inicio, un archivo rotado deja lineas de varias
    sesiones distintas sin frontera visible entre ellas."""
    dir_logs = tmp_path / "logs"
    monkeypatch.setattr(
        "utils.logging_config.obtener_dir_logs", lambda sistema=None: dir_logs
    )
    logger = logging.getLogger("zeroclick")
    logger.handlers.clear()

    configurar_logging()

    for handler in logger.handlers:
        handler.flush()
    contenido = (dir_logs / "zeroclick.log").read_text(encoding="utf-8")
    assert "sesion" in contenido.lower()

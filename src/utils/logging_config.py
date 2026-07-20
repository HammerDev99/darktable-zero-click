"""Logging interno del pipeline (SPEC-S08-G01).

Registra lo que el sistema hace en segundo plano (invocaciones de
darktable-cli, lotes, errores) en un archivo con rotacion, ademas de la
consola — asi queda trazable despues aunque nadie haya visto la terminal
en el momento. Sin dependencia externa (logging de stdlib), consistente
con la filosofia del proyecto (Result[T,E] propio, cero dependencias fuera
de PySide6 en runtime)."""

import logging
import logging.handlers
import os
import platform
from pathlib import Path

NOMBRE_LOGGER = "zeroclick"
MAX_BYTES = 5 * 1024 * 1024
BACKUP_COUNT = 3


def obtener_dir_logs(sistema: str | None = None) -> Path:
    """Directorio de logs por SO. `sistema` es inyectable para tests; por
    defecto usa platform.system() (Darwin/Windows/Linux)."""
    sistema = sistema or platform.system()

    if sistema == "Darwin":
        return Path.home() / "Library" / "Logs" / "ZeroClick"
    if sistema == "Windows":
        base = os.environ.get("LOCALAPPDATA", str(Path.home()))
        return Path(base) / "ZeroClick" / "Logs"
    # Linux u otro: sin ruta oficial documentada todavia (igual que
    # plataforma.py con Windows/Fase E), fallback razonable en XDG state.
    return Path.home() / ".local" / "state" / "zeroclick" / "logs"


def configurar_logging(nivel: int = logging.INFO) -> logging.Logger:
    """Configura (una sola vez) el logger 'zeroclick': rotacion en disco +
    consola. Llamar al arranque del CLI o de la app; devuelve el logger listo
    para usar. Llamadas repetidas no duplican handlers."""
    logger = logging.getLogger(NOMBRE_LOGGER)
    if logger.handlers:
        return logger
    logger.setLevel(nivel)

    dir_logs = obtener_dir_logs()
    dir_logs.mkdir(parents=True, exist_ok=True)

    handler_archivo = logging.handlers.RotatingFileHandler(
        dir_logs / "zeroclick.log", maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT
    )
    handler_archivo.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(handler_archivo)

    # Formato simple en consola: no duplicar lo que ya era print() legible.
    handler_consola = logging.StreamHandler()
    handler_consola.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler_consola)

    # Marca de inicio: el archivo rota y acumula varias ejecuciones, sin esta
    # linea no hay frontera visible entre una sesion y la siguiente (AUDIT_11).
    # Solo al archivo — en consola seria ruido para el uso interactivo del CLI.
    handler_archivo.handle(
        logger.makeRecord(
            NOMBRE_LOGGER, logging.INFO, __file__, 0,
            "--- sesion iniciada ---", (), None,
        )
    )

    return logger

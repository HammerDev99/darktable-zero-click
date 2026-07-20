"""Abstraccion de plataforma para localizar darktable-cli (SPEC-S02-A2).

macOS es la plataforma probada en produccion hoy. La ruta de Windows queda
diseñada (Planning 02, Fase E diferida) segun la convencion oficial de
instalacion de Darktable, pero no verificada en maquina real todavia — se
debe confirmar cuando se ejecute la Fase E.
"""

import platform
import shutil
from pathlib import Path

from zeroclick.resultado import Failure, Result, Success

RUTAS_CONOCIDAS: dict[str, list[Path]] = {
    "Darwin": [Path("/Applications/darktable.app/Contents/MacOS/darktable-cli")],
    "Windows": [Path(r"C:\Program Files\darktable\bin\darktable-cli.exe")],
}

URL_INSTALACION = "https://www.darktable.org/install/"


def detectar_darktable(sistema: str | None = None) -> Result[Path, str]:
    """Localiza darktable-cli: ruta conocida de la plataforma -> PATH -> error
    guiado. `sistema` es inyectable para tests; por defecto usa
    platform.system() (Darwin/Windows/Linux)."""
    sistema = sistema or platform.system()

    for ruta in RUTAS_CONOCIDAS.get(sistema, []):
        if ruta.exists():
            return Success(ruta)

    en_path = shutil.which("darktable-cli")
    if en_path:
        return Success(Path(en_path))

    return Failure(
        f"No se encontro darktable-cli para {sistema}. "
        f"Instala Darktable 5.6 desde {URL_INSTALACION} y vuelve a intentar."
    )

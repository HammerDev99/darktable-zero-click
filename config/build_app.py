"""Script para empaquetar la aplicación con PyInstaller (SPEC-S05-D1)."""

import os
import platform
import plistlib
import subprocess
from pathlib import Path

# Debe coincidir con view/main.py:NOMBRE_APP — no se importa desde config/
# para no acoplar el build a que src/ esté en sys.path (Planning 05, H-01/H-02).
NOMBRE_MOSTRADO = "Darktable Zero Click"


def generar_icns(png_path: Path, salida_icns: Path, sistema: str | None = None) -> Path | None:
    """Convierte el PNG maestro a .icns con `sips`/`iconutil` (nativos de
    macOS, D2 de Planning 05: sin dependencia nueva). `sistema` es inyectable
    para tests; fuera de macOS no hay iconutil disponible, así que el build
    sigue sin icono en vez de fallar (Windows ya diferido)."""
    sistema = sistema or platform.system()
    if sistema != "Darwin":
        return None

    iconset = salida_icns.with_suffix(".iconset")
    iconset.mkdir(parents=True, exist_ok=True)
    for tam in (16, 32, 128, 256, 512):
        subprocess.run(
            ["sips", "-z", str(tam), str(tam), str(png_path),
             "--out", str(iconset / f"icon_{tam}x{tam}.png")],
            check=True, capture_output=True,
        )
        subprocess.run(
            ["sips", "-z", str(tam * 2), str(tam * 2), str(png_path),
             "--out", str(iconset / f"icon_{tam}x{tam}@2x.png")],
            check=True, capture_output=True,
        )
    subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(salida_icns)], check=True
    )
    return salida_icns


def _actualizar_info_plist(app_path: Path, cambios: dict) -> None:
    """Escribe claves adicionales en el Info.plist del .app ya generado.

    PyInstaller CLI no tiene flag para CFBundleDisplayName (solo el `.spec`
    la soporta vía `info_plist=`, y el `.spec` no es la fuente de verdad del
    build — ver README §6.10). Se post-procesa el Info.plist real en vez de
    depender de eso."""
    plist_path = app_path / "Contents" / "Info.plist"
    with open(plist_path, "rb") as f:
        datos = plistlib.load(f)
    datos.update(cambios)
    with open(plist_path, "wb") as f:
        plistlib.dump(datos, f)


def empaquetar():
    """Ejecuta PyInstaller para generar el ejecutable .app en macOS."""
    root_dir = Path(__file__).resolve().parent.parent  # config/ -> raiz del proyecto

    cmd = [
        "pyinstaller",
        "--noconfirm",
        "--windowed",
        "--name=ZeroClick",
        "--add-data=src/assets:src/assets",
    ]

    icns = generar_icns(
        root_dir / "src" / "assets" / "icon" / "zeroclick.png",
        root_dir / "build" / "zeroclick.icns",
    )
    if icns is not None:
        cmd.append(f"--icon={icns}")

    cmd.append("src/__main__.py")

    env = os.environ.copy()

    print("Iniciando empaquetado con PyInstaller...")
    subprocess.run(cmd, env=env, cwd=root_dir, check=True)
    app_path = root_dir / "dist" / "ZeroClick.app"

    _actualizar_info_plist(app_path, {"CFBundleDisplayName": NOMBRE_MOSTRADO})

    print(f"Empaquetado completado en '{app_path}'")
    return app_path

def firmar_app(app_path: Path, identidad: str = "-") -> bool:
    """Firma la aplicación macOS con codesign."""
    cmd = [
        "codesign",
        "--deep",
        "--force",
        "--sign",
        identidad,
        str(app_path)
    ]
    
    print(f"Firmando aplicación con identidad '{identidad}'...")
    resultado = subprocess.run(cmd, check=False)
    if resultado.returncode == 0:
        print("Firma exitosa.")
        return True
    else:
        print(f"Falla en la firma. (Código: {resultado.returncode})")
        return False

def main():
    import sys
    app_path = empaquetar()
    identidad = "-"
    if len(sys.argv) > 1:
        identidad = sys.argv[1]
    firmar_app(app_path, identidad)

if __name__ == "__main__":
    main()

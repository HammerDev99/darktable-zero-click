"""Script para empaquetar la aplicación con PyInstaller (SPEC-S05-D1)."""

import os
import subprocess
from pathlib import Path


def empaquetar():
    """Ejecuta PyInstaller para generar el ejecutable .app en macOS."""
    root_dir = Path(__file__).parent.resolve()
    
    cmd = [
        "pyinstaller",
        "--noconfirm",
        "--windowed",
        "--name=ZeroClick",
        "--add-data=zeroclick/presets:zeroclick/presets",
        "--add-data=luts:luts",
        "zeroclick/ui/main.py"
    ]
    
    env = os.environ.copy()
    
    print("Iniciando empaquetado con PyInstaller...")
    subprocess.run(cmd, env=env, cwd=root_dir, check=True)
    app_path = root_dir / "dist" / "ZeroClick.app"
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

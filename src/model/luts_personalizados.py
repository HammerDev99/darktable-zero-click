"""Generador de LUTs .cube propios (curva de contraste + split-tone).

Complementa peliculas.py: mientras esa libreria consume peliculas descargadas
(RawTherapee, CC0), este modulo produce LUTs calculados matematicamente, sin
depender de ningun archivo externo. Cada uno se guarda en luts/Custom/ y queda
disponible en el sistema de peliculas igual que cualquier Velvia o Portra
(--pelicula "nombre", --peliculas, --previews-peliculas).

El primero, "ZeroClick Teal Orange", es el filtro validado durante el desarrollo
del Camino B: curva de contraste en S por canal + tinte teal en sombras / naranja
en luces, ponderado por luminancia Rec.709.

Uso:
    python3 -m model.luts_personalizados   # (re)genera todos los LUTs de luts/Custom/
"""

from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent  # .../src
BASE_DIR = SRC_DIR.parent  # raiz del proyecto, para mensajes relativos
DIR_CUSTOM = SRC_DIR / "assets" / "luts" / "Custom"


def _smoothstep(x):
    return x * x * (3 - 2 * x)


def generar_split_tone(path: Path, size=17, sombras=(-0.04, 0.0, 0.06),
                       luces=(0.06, 0.02, -0.05), titulo="Custom LUT"):
    """Escribe un .cube de tamano size^3. Aplica una curva de contraste en S
    por canal y luego un split-tone ponderado por luminancia (Rec.709) entre
    `sombras` (desplazamiento dR,dG,dB en zonas oscuras) y `luces` (idem en
    zonas claras)."""
    lines = [f'TITLE "{titulo}"', f"LUT_3D_SIZE {size}", ""]
    dRs, dGs, dBs = sombras
    dRl, dGl, dBl = luces
    for bi in range(size):
        for gi in range(size):
            for ri in range(size):
                r, g, b = ri / (size - 1), gi / (size - 1), bi / (size - 1)
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                r2, g2, b2 = _smoothstep(r), _smoothstep(g), _smoothstep(b)
                w = lum  # 0 sombra .. 1 luz
                r2 += dRl * w + dRs * (1 - w)
                g2 += dGl * w + dGs * (1 - w)
                b2 += dBl * w + dBs * (1 - w)
                r2 = min(1.0, max(0.0, r2))
                g2 = min(1.0, max(0.0, g2))
                b2 = min(1.0, max(0.0, b2))
                lines.append(f"{r2:.6f} {g2:.6f} {b2:.6f}")
    path.write_text("\n".join(lines) + "\n")


LUTS_PERSONALIZADOS = {
    "ZeroClick Teal Orange": dict(
        sombras=(-0.04, 0.0, 0.06),   # teal en sombras
        luces=(0.06, 0.02, -0.05),    # naranja en luces
    ),
}


def main():
    DIR_CUSTOM.mkdir(parents=True, exist_ok=True)
    for nombre, cfg in LUTS_PERSONALIZADOS.items():
        destino = DIR_CUSTOM / f"{nombre}.cube"
        generar_split_tone(destino, sombras=cfg["sombras"], luces=cfg["luces"],
                           titulo=nombre)
        print(f"  {nombre} -> {destino.relative_to(BASE_DIR)}")
    print(f"\n{len(LUTS_PERSONALIZADOS)} LUT(s) personalizados en {DIR_CUSTOM}")


if __name__ == "__main__":
    main()

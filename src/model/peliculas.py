"""Sistema de peliculas (Camino B): cada LUT de emulacion en luts/ es un look
Zero-Click seleccionable por nombre.

Los LUTs provienen de la RawTherapee Film Simulation Collection (licencia CC0,
dominio publico): HaldCLUTs .png en sRGB que replican pelicula analogica real
(Velvia, Portra, Kodachrome, Ilford...). El modulo lut3d de darktable los aplica
al final del pipeline; aqui se montan sobre una base tecnica neutra (ruido,
recuperacion de sombras/luces, contraste local) para que la pelicula ponga todo
el caracter de color.

Uso:
    python3 orquestador.py --peliculas            # listar las disponibles
    python3 orquestador.py --pelicula "portra 400"  # procesar lote con esa pelicula
"""

import struct
import unicodedata
from pathlib import Path

from zeroclick.presets import (
    build_xmp,
    denoiseprofile_v12_auto,
    diffuse_v2,
    sigmoid_v3,
    toneequal_v2,
)

BASE_DIR = Path(__file__).resolve().parent.parent  # raiz del proyecto (fotos_raw/, luts/, presets/)
DIR_LUTS = BASE_DIR / "luts"

EXT_LUT = {".png", ".cube", ".3dl"}

# Seleccion curada para previews: iconos del color analogico, elegidos para
# contenido de agua/aventura.
CURADAS = [
    "Fuji Velvia 50",
    "Fuji Provia 100F",
    "Kodak Portra 400 UC 2",
    "Kodak Ektachrome 100 VS",
    "Kodak Kodachrome 64",
    "Kodak Ektar 100",
    "Fuji Superia 200 XPRO",
    "Lomography X-Pro Slide 200",
    "Ilford HP5 2",
    "Kodak TRI-X 400 2",
    "ZeroClick Teal Orange",  # propio: ver luts_personalizados.py
]


def _normalizar(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return t.lower().replace("-", " ").replace("_", " ")


def listar_peliculas():
    """Devuelve {nombre_visible: ruta_relativa_a_luts} de todos los LUTs."""
    if not DIR_LUTS.is_dir():
        return {}
    resultado = {}
    for p in sorted(DIR_LUTS.rglob("*")):
        if p.is_file() and p.suffix.lower() in EXT_LUT:
            resultado[p.stem] = str(p.relative_to(DIR_LUTS))
    return resultado


def _filtrar_por_palabras(catalogo, query_normalizada):
    """Candidatos cuyo nombre contiene TODAS las palabras del query."""
    palabras = query_normalizada.split()
    return {n: r for n, r in catalogo.items()
            if all(p in _normalizar(n) for p in palabras)}


def _candidato_exacto(candidatos, query_normalizada):
    """Si algun candidato coincide con el query completo (ignorando may/tildes),
    ese gana sobre cualquier otro por ambiguo que sea el conjunto."""
    for nombre, ruta in candidatos.items():
        if _normalizar(nombre) == query_normalizada:
            return nombre, ruta
    return None


def _candidato_neutro_unico(candidatos):
    """Si solo una variante no lleva sufijo de push/pull (+/-), es la eleccion
    natural: 'velvia 50' debe resolver a la version neutra, no a un pull '-'."""
    neutras = [n for n in candidatos if not n.rstrip().endswith(("+", "-"))]
    if len(neutras) == 1:
        nombre = neutras[0]
        return nombre, candidatos[nombre]
    return None


def resolver_pelicula(nombre):
    """Busqueda difusa: todas las palabras del query deben aparecer en el nombre.
    Devuelve (nombre_visible, ruta_relativa) o lista de candidatos si es ambiguo.

    Cadena de prioridad cuando hay mas de un candidato: coincidencia exacta del
    texto completo > variante neutra unica (sin sufijo +/-) > ambiguo (se
    devuelve la lista para que el usuario afine la busqueda)."""
    query_normalizada = _normalizar(nombre)
    candidatos = _filtrar_por_palabras(listar_peliculas(), query_normalizada)

    if not candidatos:
        return None, []
    if len(candidatos) == 1:
        return next(iter(candidatos.items())), []

    resuelto = (_candidato_exacto(candidatos, query_normalizada)
                or _candidato_neutro_unico(candidatos))
    if resuelto:
        return resuelto, []
    return None, sorted(candidatos)


def lut3d_v3(ruta_relativa):
    """Params del modulo lut3d (12940 bytes): ruta relativa a def_path, sRGB,
    interpolacion tetraedrica."""
    fp = ruta_relativa.encode("utf-8")
    assert len(fp) < 512, f"ruta demasiado larga: {ruta_relativa}"
    p = fp + b"\x00" * (512 - len(fp))
    p += struct.pack("<iii", 0, 0, 0)   # sRGB, tetrahedral, sin lut comprimida
    p += b"\x00" * (2048 * 2 * 3)       # c_clut vacio
    p += b"\x00" * 128                  # lutname vacio
    assert len(p) == 12940
    return p


def construir_xmps_pelicula(ruta_relativa, destino_raw: Path, destino_jpg: Path):
    """Genera el par de XMP (RAW/JPG) para una pelicula: base tecnica neutra +
    lut3d. Sin velvia ni color balance: el color lo pone la pelicula."""
    base_comun = [
        ("toneequal", 2, toneequal_v2("soft", 0.25)),
        ("diffuse", 2, diffuse_v2("fast")),
    ]
    lut = ("lut3d", 3, lut3d_v3(ruta_relativa))

    raw_items = [("denoiseprofile", 12, denoiseprofile_v12_auto())]
    raw_items += base_comun
    raw_items.append(("sigmoid", 3, sigmoid_v3(1.5, 0.0)))
    raw_items.append(lut)

    jpg_items = list(base_comun) + [lut]

    destino_raw.write_text(build_xmp(raw_items))
    destino_jpg.write_text(build_xmp(jpg_items))

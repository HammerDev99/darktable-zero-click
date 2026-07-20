"""Biblioteca de presets profesionales para el flujo Zero-Click.

Genera en presets/ un par de XMP por cada look (<nombre>_raw.xmp y <nombre>_jpg.xmp),
con parametros binarios empaquetados segun los structs reales de darktable 5.6.

Uso:
    python3 presets.py            # genera todos los XMP
    python3 orquestador.py vivido # procesa el lote con ese look

Biblioteca orientada a publicaciones de Instagram y TikTok: escenas de aventura,
agua y adrenalina. Los looks tienen mas punch que un revelado neutro de escritorio
porque se consumen en pantallas moviles, en miniatura y con la compresion de la
plataforma encima.

Escenas:
- natural:    base segura para cualquier publicacion.
- oceano:     superficie del mar, olas, snorkel — teal vibrante.
- profundo:   buceo/apnea bajo el agua — devuelve los rojos que absorbe el agua.
- tormenta:   lluvia y mar gris — drama frio con textura fuerte.
- adrenalina: accion y deporte — grit, contraste alto, teal & orange sutil.
- dorado:     atardecer en el agua — luces ambar, sombras teal cinematograficas.
- tropical:   isla/playa a pleno dia — aireado, sombras abiertas, turquesas vivos.
- bn:         blanco y negro dramatico para accion.

Motor mejorado (Camino A): cada escena suma tres modulos auto-inteligentes que
atacan las debilidades tipicas del contenido de agua/accion:
- tone equalizer (compress shadows/highlights, preset oficial EIGF): recupera
  cielos reventados y abre neopreno negro en la misma toma (rango dinamico alto).
- haze removal (adaptativo): limpia la turbidez del agua y la bruma marina; se
  auto-escala por imagen.
- velvia: hace saltar turquesas y coral actuando solo sobre lo poco saturado,
  sin tocar piel ni cielo.
"""

import math
import struct
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # raiz del proyecto (fotos_raw/, luts/, presets/)
DIR_PRESETS = BASE_DIR / "presets"


@dataclass(frozen=True)
class Escena:
    """Definicion declarativa de un look. Congelada y con campos tipados:
    un typo en un nombre de campo falla de inmediato (TypeError) en vez de
    ignorarse en silencio y producir un look mal generado."""
    desc: str
    sigmoid: tuple[float, float]        # (contraste, skew) — solo RAW
    diffuse: str | None                 # "fast" | "normal" | None
    te: tuple[str, float] | None        # (topologia, fuerza) del tone equalizer
    haze: float                         # 0 = desactivado
    velvia: float                       # 0 = desactivado
    cb: dict = field(default_factory=dict)  # kwargs de colorbalancergb_v5


def f(*vals):
    return b"".join(struct.pack("<f", v) for v in vals)


def i(*vals):
    return b"".join(struct.pack("<i", v) for v in vals)


# --- constructores de parametros (structs verificados de darktable 5.6) ---

def sigmoid_v3(contrast=1.5, skew=0.0):
    p = f(contrast, skew, 100.0, 0.0152)
    p += i(0)          # per channel
    p += f(100.0)      # preservar hue
    p += f(0.0) * 6    # insets/rotaciones RGB
    p += f(0.0)        # purity
    p += i(0)          # primarios del perfil de trabajo
    assert len(p) == 56
    return p


def colorbalancergb_v5(shadows=(0, 0, 0), midtones=(0, 0, 0), highlights=(0, 0, 0),
                       global_=(0, 0, 0), sat_global=0.0, sat_highlights=0.0,
                       sat_midtones=0.0, sat_shadows=0.0, vibrance=0.0,
                       contrast=0.0, chroma_global=0.0, brilliance_shadows=0.0):
    sY, sC, sH = shadows
    mY, mC, mH = midtones
    hY, hC, hH = highlights
    gY, gC, gH = global_
    p = f(sY, sC, sH, mY, mC, mH, hY, hC, hH, gY, gC, gH)
    p += f(1.0, 0.0, 1.0)                     # pesos sombras/fulcro blanco/altas luces
    p += f(0.0, 0.0, chroma_global, 0.0)      # chroma s/h/global/m
    p += f(sat_global, sat_highlights, sat_midtones, sat_shadows)
    p += f(0.0)                               # hue_angle
    p += f(0.0, 0.0, 0.0, brilliance_shadows) # brilliance g/h/m/s
    p += f(0.1845)                            # mask_grey_fulcrum
    p += f(vibrance, 0.1845, contrast)
    p += i(1)                                 # formula de saturacion JzAzBz
    assert len(p) == 132
    return p


def diffuse_v2(variante="fast"):
    if variante == "fast":   # preset oficial "local contrast | fast"
        p = i(1) + f(0.0) + i(512) + f(0.01, 0.05)
        p += f(0.0, 0.0, 5.0, 0.0) + f(0.0) + f(0.0, 0.0, -0.5, 0.0)
        p += i(512)
    else:                    # preset oficial "local contrast | normal"
        p = i(10) + f(0.0) + i(384) + f(1.0, 1.0)
        p += f(-2.5, 0.0, 0.0, -2.5) + f(0.0) + f(-0.5, 0.0, 0.0, -0.5)
        p += i(512)
    assert len(p) == 60
    return p


def denoiseprofile_v12_auto():
    BANDS, CHANNELS = 7, 6
    p = f(1.0, 7.0, 1.0, 1.0, 0.0, 0.0, 0.1, 1.0)
    p += f(-1.0, 0.0, 0.0)   # a[0]=-1 -> auto-detectar perfil por camara/ISO
    p += f(0.0, 0.0, 0.0)
    p += i(4)                # wavelets auto
    for _ in range(CHANNELS):
        p += f(*[k / (BANDS - 1.0) for k in range(BANDS)])
    for _ in range(CHANNELS):
        p += f(*[0.5] * BANDS)
    p += i(1, 1, 1, 1, 1)
    assert len(p) == 416
    return p


# Topologias de los presets oficiales "compress shadows/highlights" (toneequal.c):
# (blending, feathering, iterations). Todas usan EIGF + norma euclidea + exposure
# compensation -1.57 EV, que es como los envia darktable.
_TE_TOPOLOGIA = {"soft": (5.0, 1.0, 1), "medium": (3.0, 7.0, 3), "strong": (2.0, 20.0, 5)}


def toneequal_v2(topologia, step):
    """Recuperacion de sombras y luces. 'step' controla la fuerza de la curva
    (0.25 suave, 0.45 media, 0.65 fuerte), replicando la formula oficial."""
    blending, feathering, iterations = _TE_TOPOLOGIA[topologia]
    p = f(
        step,             # blacks (noise)
        5 / 3 * step,     # deep shadows
        5 / 3 * step,     # shadows
        step,             # light shadows
        0.0,              # mid-tones
        -step,            # dark highlights
        -5 / 3 * step,    # highlights
        -5 / 3 * step,    # whites
        -step,            # speculars
        blending,         # smoothing diameter
        math.sqrt(2.0),   # smoothing
        feathering,       # edges feathering
        0.0,              # quantization
        0.0,              # contrast_boost
        -1.57,            # exposure_boost (mask compensation)
    )
    p += i(4)             # details = EIGF
    p += i(4)             # method = norma euclidea RGB
    p += i(iterations)
    assert len(p) == 72
    return p


def hazeremoval_v3(strength=0.2, distance=0.2):
    p = f(strength, distance)
    p += i(0)             # compatibility_mode = FALSE
    p += i(1)             # adaptive = TRUE (se auto-escala por imagen)
    assert len(p) == 16
    return p


def velvia_v2(strength=25.0, bias=1.0):
    p = f(strength, bias)
    assert len(p) == 8
    return p


# --- definicion de los looks ---
# cb = ajustes de color balance rgb; sigmoid solo aplica a RAW; el contraste JPG
# lo aporta el propio color balance rgb (los JPG ya vienen tone-mapeados).

PRESETS = {
    "natural": Escena(
        desc="Base segura para cualquier publicacion: neutro con punch sutil",
        sigmoid=(1.5, 0.0), diffuse="fast",
        te=("soft", 0.25), haze=0.15, velvia=18.0,
        cb=dict(sat_global=0.06, vibrance=0.07, contrast=0.05),
    ),
    "oceano": Escena(
        desc="Superficie del mar, olas, snorkel: teal vibrante con punch",
        sigmoid=(1.7, 0.0), diffuse="fast",
        te=("soft", 0.25), haze=0.25, velvia=28.0,
        cb=dict(sat_global=0.12, vibrance=0.12, contrast=0.10,
                chroma_global=0.04, shadows=(0.0, 0.015, 195.0)),
    ),
    "profundo": Escena(
        desc="Buceo y apnea bajo el agua: devuelve los rojos que absorbe el agua",
        sigmoid=(1.65, 0.0), diffuse="fast",
        # La calidez que devuelve el rojo va SOLO en los medios tonos (el cuerpo de
        # agua), no global: asi un cielo neutro no se tiñe. Brilla en tomas de buceo
        # reales (azul dominante, sin cielo).
        te=("soft", 0.28), haze=0.12, velvia=6.0,
        cb=dict(sat_global=0.10, vibrance=0.08, contrast=0.10,
                midtones=(0.0, 0.016, 28.0), shadows=(0.0, 0.010, 25.0)),
    ),
    "tormenta": Escena(
        desc="Lluvia y mar gris: drama frio, textura fuerte de gotas y agua",
        sigmoid=(1.8, 0.0), diffuse="normal",
        te=("medium", 0.45), haze=0.20, velvia=12.0,
        cb=dict(sat_global=0.0, vibrance=0.04, contrast=0.14,
                shadows=(0.0, 0.02, 210.0), highlights=(0.0, 0.008, 220.0)),
    ),
    "adrenalina": Escena(
        desc="Accion y deporte: grit, contraste alto, teal & orange sutil",
        sigmoid=(1.9, 0.0), diffuse="normal",
        te=("strong", 0.60), haze=0.20, velvia=15.0,
        cb=dict(sat_global=0.04, vibrance=0.06, contrast=0.16,
                shadows=(0.0, 0.02, 205.0), highlights=(0.0, 0.015, 40.0),
                sat_shadows=-0.08),
    ),
    "dorado": Escena(
        desc="Atardecer en el agua: luces ambar, sombras teal cinematograficas",
        sigmoid=(1.65, 0.0), diffuse="fast",
        # Ambar solo en altas luces + teal en sombras (look atardecer). Sin calidez
        # global ni haze, para no ensuciar cielos que no son de atardecer.
        te=("soft", 0.22), haze=0.0, velvia=6.0,
        cb=dict(sat_global=0.08, vibrance=0.07, contrast=0.08,
                highlights=(0.0, 0.014, 42.0), shadows=(0.0, 0.020, 210.0)),
    ),
    "tropical": Escena(
        desc="Isla y playa a pleno dia: aireado, sombras abiertas, turquesas vivos",
        sigmoid=(1.45, 0.0), diffuse="fast",
        te=("soft", 0.25), haze=0.20, velvia=30.0,
        cb=dict(sat_global=0.10, vibrance=0.15, contrast=0.06,
                chroma_global=0.05, highlights=(0.0, 0.01, 55.0),
                brilliance_shadows=0.06),
    ),
    "bn": Escena(
        desc="Blanco y negro dramatico para accion: contraste y textura fuertes",
        sigmoid=(1.8, 0.0), diffuse="normal",
        te=("medium", 0.45), haze=0.15, velvia=0.0,
        cb=dict(sat_global=-1.0, contrast=0.16),
    ),
}


def history_item(num, operation, modversion, params):
    return f"""     <rdf:li
      darktable:num="{num}"
      darktable:operation="{operation}"
      darktable:enabled="1"
      darktable:modversion="{modversion}"
      darktable:params="{params.hex()}"
      darktable:multi_name=""
      darktable:multi_priority="0"/>"""


def build_xmp(items):
    entries = "\n".join(history_item(n, op, ver, params)
                        for n, (op, ver, params) in enumerate(items))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="XMP Core 4.4.0-Exiv2">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description rdf:about=""
    xmlns:xmp="http://ns.adobe.com/xap/1.0/"
    xmlns:darktable="http://darktable.sf.net/"
    darktable:xmp_version="5"
    darktable:raw_params="0"
    darktable:auto_presets_applied="0"
    darktable:history_end="{len(items)}">
   <darktable:history>
    <rdf:Seq>
{entries}
    </rdf:Seq>
   </darktable:history>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>
"""


def ensamblar_escena(escena: Escena) -> tuple[list, list]:
    """Devuelve (raw_items, jpg_items): las listas de modulos de una escena."""
    # Modulos "auto-inteligentes" comunes a RAW y JPG (Camino A).
    comunes = []
    if escena.haze:
        comunes.append(("hazeremoval", 3, hazeremoval_v3(strength=escena.haze)))
    if escena.te:
        comunes.append(("toneequal", 2, toneequal_v2(*escena.te)))
    if escena.diffuse:
        comunes.append(("diffuse", 2, diffuse_v2(escena.diffuse)))
    if escena.velvia:
        comunes.append(("velvia", 2, velvia_v2(strength=escena.velvia)))
    comunes.append(("colorbalancergb", 5, colorbalancergb_v5(**escena.cb)))

    # RAW suma reduccion de ruido perfilada + mapeo de tonos sigmoid.
    raw_items = [("denoiseprofile", 12, denoiseprofile_v12_auto())]
    raw_items += comunes
    raw_items.append(("sigmoid", 3, sigmoid_v3(*escena.sigmoid)))

    # JPG ya viene tone-mapeado: mismos modulos comunes, sin denoise ni sigmoid.
    return raw_items, list(comunes)


def main():
    DIR_PRESETS.mkdir(exist_ok=True)
    for nombre, escena in PRESETS.items():
        raw_items, jpg_items = ensamblar_escena(escena)
        (DIR_PRESETS / f"{nombre}_raw.xmp").write_text(build_xmp(raw_items))
        (DIR_PRESETS / f"{nombre}_jpg.xmp").write_text(build_xmp(jpg_items))
        print(f"  {nombre:12s} -> {escena.desc}")
    print(f"\n{len(PRESETS)} presets generados en {DIR_PRESETS}")


if __name__ == "__main__":
    main()

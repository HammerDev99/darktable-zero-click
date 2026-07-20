"""Orquestador Zero-Click: procesa lotes de fotos con darktable-cli en paralelo,
con salida lista para publicar en Instagram y TikTok.

Uso:
    python3 orquestador.py                  # lote completo con el preset 'natural'
    python3 orquestador.py oceano           # lote completo con otra escena
    python3 orquestador.py --lista          # ver escenas disponibles
    python3 orquestador.py --previews       # 1 foto de muestra con TODAS las escenas
    python3 orquestador.py --previews IMG_0145.jpg   # muestra especifica
    python3 orquestador.py oceano --completo # resolucion completa (para archivo/impresion)

Modo pelicula (LUTs de emulacion analogica en luts/, coleccion RawTherapee CC0):
    python3 orquestador.py --peliculas               # listar peliculas disponibles
    python3 orquestador.py --pelicula "portra 400"   # lote con esa pelicula
    python3 orquestador.py --previews-peliculas      # muestra con 10 peliculas curadas

Por defecto exporta a maximo 1080x1920 (9:16 exacto de Reels/TikTok/Stories) con
calidad JPEG 88 y sRGB: Instagram recomprime lo que pase de 1080 px de ancho o
~1.5 MB, asi que entregar el tamano exacto evita su doble compresion.

Cada proceso corre aislado (configdir temporal propio + base de datos en RAM),
por lo que no hay colisiones de base de datos al paralelizar.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import peliculas
from presets import PRESETS

DARKTABLE_CLI = "/Applications/darktable.app/Contents/MacOS/darktable-cli"

BASE_DIR = Path(__file__).resolve().parent
DIR_ENTRADA = BASE_DIR / "fotos_raw"
DIR_SALIDA = BASE_DIR / "fotos_procesadas"
DIR_PRESETS = BASE_DIR / "presets"
DIR_LUTS = BASE_DIR / "luts"
DIR_XMP_PELICULAS = DIR_PRESETS / "peliculas"

EXT_RAW = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".raf",
           ".orf", ".rw2", ".pef", ".srw", ".nrw", ".raw"}
EXT_JPG = {".jpg", ".jpeg"}

MAX_WORKERS = 3

# Redes sociales: 1080x1920 (9:16 de Reels/TikTok) y calidad 88 para esquivar
# la doble compresion de Instagram. --completo: resolucion original, calidad 95.
SOCIAL = dict(ancho=1080, alto=1920, calidad=88)
COMPLETO = dict(ancho=0, alto=0, calidad=95)


def dimensiones_jpg(ruta: Path) -> tuple[int, int] | None:
    """Lee (ancho, alto) de un JPEG parseando su marcador SOF (solo stdlib)."""
    SIN_PAYLOAD = set(range(0xD0, 0xDA)) | {0x00, 0x01, 0xFF}  # RST, SOI, EOI, relleno
    SOF = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}          # SOF0-15 menos DHT/JPG/DAC
    try:
        with open(ruta, "rb") as fh:
            if fh.read(2) != b"\xff\xd8":
                return None
            while True:
                byte = fh.read(1)
                if not byte:
                    return None
                if byte != b"\xff":
                    continue
                marcador = fh.read(1)
                if not marcador or marcador[0] in SIN_PAYLOAD:
                    continue
                if marcador[0] in SOF:
                    fh.read(3)  # longitud (2) + precision (1)
                    alto = int.from_bytes(fh.read(2), "big")
                    ancho = int.from_bytes(fh.read(2), "big")
                    return ancho, alto
                longitud = int.from_bytes(fh.read(2), "big")
                if longitud < 2:
                    return None
                fh.seek(longitud - 2, 1)
    except OSError:
        return None


def xmp_para(entrada: Path, preset: str) -> Path:
    tipo = "raw" if entrada.suffix.lower() in EXT_RAW else "jpg"
    if preset.startswith("pelicula:"):
        return DIR_XMP_PELICULAS / f"{preset.removeprefix('pelicula:')}_{tipo}.xmp"
    return DIR_PRESETS / f"{preset}_{tipo}.xmp"


def slug_pelicula(nombre: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in nombre.lower()).strip("-")


def preparar_pelicula(nombre_visible: str, ruta_relativa: str) -> str:
    """Genera (si hace falta) el par de XMP de una pelicula y devuelve su clave
    de preset interna 'pelicula:<slug>'."""
    DIR_XMP_PELICULAS.mkdir(parents=True, exist_ok=True)
    slug = slug_pelicula(nombre_visible)
    peliculas.construir_xmps_pelicula(
        ruta_relativa,
        DIR_XMP_PELICULAS / f"{slug}_raw.xmp",
        DIR_XMP_PELICULAS / f"{slug}_jpg.xmp",
    )
    return f"pelicula:{slug}"


def procesar_imagen(entrada: Path, salida: Path, preset: str,
                    hilos_omp: int, tamano: dict) -> tuple[Path, bool, str]:
    if salida.exists():
        return entrada, True, "ya existia (omitida)"

    configdir = tempfile.mkdtemp(prefix="dt_zeroclick_")
    comando = [
        DARKTABLE_CLI,
        str(entrada),
        str(xmp_para(entrada, preset)),
        str(salida),
        "--width", str(tamano["ancho"]),
        "--height", str(tamano["alto"]),
        # Politica de resolucion: NUNCA escalar hacia arriba — inventar pixeles
        # degrada la calidad. Si la fuente es menor al objetivo, se exporta tal
        # cual y se avisa (ver chequeo post-export).
        "--upscale", "false",
        "--core",
        "--configdir", configdir,
        "--library", ":memory:",
        "--conf", f"plugins/imageio/format/jpeg/quality={tamano['calidad']}",
        "--conf", "plugins/darkroom/workflow=scene-referred (sigmoid)",
        "--conf", f"plugins/darkroom/lut3d/def_path={DIR_LUTS}",
        "--conf", "opencl=FALSE",
    ]
    env = os.environ | {"OMP_NUM_THREADS": str(hilos_omp)}

    try:
        resultado = subprocess.run(comando, capture_output=True, text=True,
                                   env=env, timeout=600)
        if resultado.returncode != 0 or not salida.exists():
            detalle = resultado.stderr.strip().splitlines()
            return entrada, False, detalle[-1] if detalle else "error desconocido"
        mensaje = salida.name
        if tamano["ancho"]:  # modo social: verificar que la fuente alcanzo el objetivo
            dims = dimensiones_jpg(salida)
            if dims and max(dims) < 1080:
                mensaje += (f"  [AVISO: {dims[0]}x{dims[1]} — la foto original es "
                            f"menor al objetivo de redes; se exporto sin ampliar]")
        return entrada, True, mensaje
    except subprocess.TimeoutExpired:
        return entrada, False, "timeout (10 min)"
    finally:
        shutil.rmtree(configdir, ignore_errors=True)


def ejecutar_lote(trabajos, tamano) -> tuple[int, int]:
    """trabajos: lista de (entrada, salida, preset). Devuelve (ok, errores)."""
    hilos_omp = max(1, (os.cpu_count() or 4) // MAX_WORKERS)
    inicio = time.monotonic()
    ok = errores = 0
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futuros = [executor.submit(procesar_imagen, e, s, p, hilos_omp, tamano)
                   for e, s, p in trabajos]
        for futuro in futuros:
            entrada, exito, mensaje = futuro.result()
            if exito:
                ok += 1
                print(f"  [OK]    {entrada.name} -> {mensaje}")
            else:
                errores += 1
                print(f"  [ERROR] {entrada.name}: {mensaje}")
    duracion = time.monotonic() - inicio
    print(f"\nFinalizado en {duracion:.1f}s: {ok} correctas, {errores} con error.")
    return ok, errores


def listar_imagenes() -> list[Path]:
    extensiones = EXT_RAW | EXT_JPG
    return sorted(f for f in DIR_ENTRADA.iterdir()
                  if f.is_file() and f.suffix.lower() in extensiones)


def verificar_presets(nombres) -> bool:
    faltantes = [n for n in nombres
                 if not (DIR_PRESETS / f"{n}_raw.xmp").exists()
                 or not (DIR_PRESETS / f"{n}_jpg.xmp").exists()]
    if faltantes:
        print(f"Faltan XMP de: {', '.join(faltantes)}. Ejecuta: python3 presets.py")
        return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Procesado Zero-Click con darktable")
    parser.add_argument("preset", nargs="?", default="natural",
                        help="escena a aplicar (ver --lista)")
    parser.add_argument("--lista", action="store_true",
                        help="muestra las escenas disponibles")
    parser.add_argument("--previews", nargs="?", const="__primera__", default=None,
                        metavar="FOTO",
                        help="genera una muestra con TODAS las escenas")
    parser.add_argument("--completo", action="store_true",
                        help="exporta a resolucion completa (default: 1080x1920 para redes)")
    parser.add_argument("--peliculas", action="store_true",
                        help="lista las peliculas (LUTs) disponibles en luts/")
    parser.add_argument("--pelicula", default=None, metavar="NOMBRE",
                        help="procesa el lote con una pelicula, ej. 'portra 400'")
    parser.add_argument("--previews-peliculas", nargs="?", const="__primera__",
                        default=None, metavar="FOTO",
                        help="genera una muestra con las 10 peliculas curadas")
    args = parser.parse_args()
    tamano = COMPLETO if args.completo else SOCIAL

    if args.lista:
        print("Escenas disponibles (optimizadas para Instagram/TikTok):\n")
        for nombre, cfg in PRESETS.items():
            print(f"  {nombre:12s} {cfg['desc']}")
        return 0

    if args.peliculas:
        todas = peliculas.listar_peliculas()
        if not todas:
            print(f"No hay LUTs en {DIR_LUTS}. Coloca alli .png/.cube/.3dl.")
            return 1
        print(f"{len(todas)} peliculas en luts/ "
              f"(usa: python3 orquestador.py --pelicula \"nombre\"):\n")
        for nombre in todas:
            marca = "  *" if nombre in peliculas.CURADAS else "   "
            print(f"{marca} {nombre}")
        print("\n  * = seleccion curada para agua/aventura")
        return 0

    if not DIR_ENTRADA.is_dir():
        print(f"ERROR CRITICO: no existe la carpeta de entrada {DIR_ENTRADA}")
        return 1
    archivos = listar_imagenes()
    if not archivos:
        print(f"No se encontraron imagenes validas en {DIR_ENTRADA}")
        return 0

    def resolver_muestra(valor):
        if valor == "__primera__":
            return archivos[0]
        muestra = DIR_ENTRADA / valor
        return muestra if muestra.exists() else None

    if args.previews is not None:
        if not verificar_presets(PRESETS):
            return 1
        muestra = resolver_muestra(args.previews)
        if muestra is None:
            print(f"No existe esa foto en {DIR_ENTRADA}")
            return 1
        dir_previews = DIR_SALIDA / "previews"
        dir_previews.mkdir(parents=True, exist_ok=True)
        trabajos = [(muestra, dir_previews / f"{muestra.stem}__{p}.jpg", p)
                    for p in PRESETS]
        print(f"Generando {len(trabajos)} previews de {muestra.name}...\n")
        _, errores = ejecutar_lote(trabajos, tamano)
        print(f"Previews en: {dir_previews}")
        return 1 if errores else 0

    if args.previews_peliculas is not None:
        muestra = resolver_muestra(args.previews_peliculas)
        if muestra is None:
            print(f"No existe esa foto en {DIR_ENTRADA}")
            return 1
        dir_previews = DIR_SALIDA / "previews_peliculas"
        dir_previews.mkdir(parents=True, exist_ok=True)
        trabajos = []
        for nombre in peliculas.CURADAS:
            resultado, ambiguos = peliculas.resolver_pelicula(nombre)
            if resultado is None:
                print(f"  [AVISO] '{nombre}' no encontrada"
                      + (f" (ambigua: {ambiguos[:3]})" if ambiguos else ""))
                continue
            visible, ruta = resultado
            clave = preparar_pelicula(visible, ruta)
            slug = clave.removeprefix("pelicula:")
            trabajos.append((muestra, dir_previews / f"{muestra.stem}__{slug}.jpg", clave))
        print(f"Generando {len(trabajos)} previews de pelicula de {muestra.name}...\n")
        _, errores = ejecutar_lote(trabajos, tamano)
        print(f"Previews en: {dir_previews}")
        return 1 if errores else 0

    if args.pelicula:
        resultado, ambiguos = peliculas.resolver_pelicula(args.pelicula)
        if resultado is None:
            if ambiguos:
                print(f"'{args.pelicula}' es ambigua. Candidatas:\n")
                for c in ambiguos[:15]:
                    print(f"   {c}")
            else:
                print(f"No se encontro ninguna pelicula para '{args.pelicula}'. "
                      f"Usa --peliculas para ver la lista.")
            return 1
        visible, ruta = resultado
        clave = preparar_pelicula(visible, ruta)
        slug = clave.removeprefix("pelicula:")
        DIR_SALIDA.mkdir(parents=True, exist_ok=True)
        trabajos = [(f, DIR_SALIDA / f"{f.stem}_{slug}.jpg", clave)
                    for f in archivos]
        modo = "resolucion completa" if args.completo else "1080x1920 para redes"
        print(f"Procesando {len(trabajos)} imagenes con la pelicula "
              f"'{visible}' ({modo})...\n")
        _, errores = ejecutar_lote(trabajos, tamano)
        print(f"Salida: {DIR_SALIDA}")
        return 1 if errores else 0

    if args.preset not in PRESETS:
        print(f"Preset desconocido: '{args.preset}'. Usa --lista para verlos.")
        return 1
    if not verificar_presets([args.preset]):
        return 1

    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    trabajos = [(f, DIR_SALIDA / f"{f.stem}_{args.preset}.jpg", args.preset)
                for f in archivos]
    modo = "resolucion completa" if args.completo else "1080x1920 para redes"
    print(f"Procesando {len(trabajos)} imagenes con la escena "
          f"'{args.preset}' ({modo})...\n")
    _, errores = ejecutar_lote(trabajos, tamano)
    print(f"Salida: {DIR_SALIDA}")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())

"""Orquestador Zero-Click: procesa lotes de fotos con darktable-cli en paralelo,
con salida lista para publicar en Instagram y TikTok.

Uso (módulo ejecutable, sin shim de compatibilidad en la raíz):
    python3 -m model.orquestador                  # lote completo con el preset 'natural'
    python3 -m model.orquestador oceano           # lote completo con otra escena
    python3 -m model.orquestador --lista          # ver escenas disponibles
    python3 -m model.orquestador --previews       # 1 foto de muestra con TODAS las escenas
    python3 -m model.orquestador --previews IMG_0145.jpg   # muestra especifica
    python3 -m model.orquestador oceano --completo # resolucion completa (para archivo/impresion)

Modo pelicula (LUTs de emulacion analogica en luts/, coleccion RawTherapee CC0):
    python3 -m model.orquestador --peliculas               # listar peliculas disponibles
    python3 -m model.orquestador --pelicula "portra 400"   # lote con esa pelicula
    python3 -m model.orquestador --previews-peliculas      # muestra con 10 peliculas curadas

Por defecto exporta a maximo 1080x1920 (9:16 exacto de Reels/TikTok/Stories) con
calidad JPEG 88 y sRGB: Instagram recomprime lo que pase de 1080 px de ancho o
~1.5 MB, asi que entregar el tamano exacto evita su doble compresion.

Cada proceso corre aislado (configdir temporal propio + base de datos en RAM),
por lo que no hay colisiones de base de datos al paralelizar.
"""

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from model import peliculas
from model.presets import PRESETS
from utils.logging_config import NOMBRE_LOGGER, configurar_logging
from utils.plataforma import detectar_darktable
from utils.resultado import Failure, Success

logger = logging.getLogger(NOMBRE_LOGGER)

SRC_DIR = Path(__file__).resolve().parent.parent  # .../src
BASE_DIR = SRC_DIR.parent  # raiz del proyecto
DIR_DATOS = BASE_DIR / "data"  # fotos_raw/, fotos_procesadas/: datos personales, no assets
DIR_ENTRADA = DIR_DATOS / "fotos_raw"
DIR_SALIDA = DIR_DATOS / "fotos_procesadas"
DIR_PRESETS = SRC_DIR / "assets" / "presets"
DIR_LUTS = SRC_DIR / "assets" / "luts"
DIR_XMP_PELICULAS = DIR_PRESETS / "peliculas"

EXT_RAW = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".raf",
           ".orf", ".rw2", ".pef", ".srw", ".nrw", ".raw"}
EXT_JPG = {".jpg", ".jpeg"}

MAX_WORKERS = 3

# Politica de resolucion para redes: por debajo de este lado largo, Instagram
# muestra la foto por debajo de su optimo (ver README, "Politica de resolucion").
LADO_LARGO_REDES = 1080

TIMEOUT_POR_FOTO_SEGUNDOS = 600  # 10 min: generoso para RAW pesados en maquinas lentas


# SPEC-S10-I05 (DIF-05-04): ETIQUETAS_FORMATO es la unica fuente de verdad
# para los formatos validos -- view/app.py arma el combo iterandola, en vez
# de tener una tripleta hardcodeada aparte (antes en sync por casualidad,
# no por diseno: si alguien agrega un formato aca y no alla, quedaba roto).
# darktable-cli solo reconoce "tif" (3 letras) en --out-ext: con "tiff"
# termina en codigo 0 pero no escribe archivo -- verificado empiricamente
# contra el binario real (Planning 04 / Sprint 08, spike G-04).
ETIQUETAS_FORMATO: dict[str, str] = {"jpg": "JPEG", "png": "PNG", "tif": "TIFF"}
FORMATOS_VALIDOS = frozenset(ETIQUETAS_FORMATO)


@dataclass(frozen=True)
class Tamano:
    """Perfil de exportacion: limites de encaje (0 = sin limite) y calidad JPEG.

    `formato` (SPEC-S08-G04): extension de salida sin punto. Default "jpg"
    para no romper a los llamadores existentes. Validado contra
    FORMATOS_VALIDOS en __post_init__ (SPEC-S09-H05, DIF-04-10): hoy no es
    explotable (la UI solo ofrece esos 3 valores), pero un valor invalido
    pasado programaticamente fallaba tarde y sin mensaje claro, con el
    ValueError generico de Path.with_suffix()."""
    ancho: int
    alto: int
    calidad: int
    formato: str = "jpg"

    def __post_init__(self) -> None:
        if self.formato not in FORMATOS_VALIDOS:
            raise ValueError(
                f"formato invalido: {self.formato!r} (validos: {sorted(FORMATOS_VALIDOS)})"
            )


SOCIAL = Tamano(ancho=LADO_LARGO_REDES, alto=1920, calidad=88)
COMPLETO = Tamano(ancho=0, alto=0, calidad=95)


@dataclass(frozen=True)
class Look:
    """Un look aplicable a una foto — escena curada o pelicula — con una interfaz
    unica: el par de XMP que lo implementa. Es el punto de entrada pensado tambien
    para la futura GUI (Planning 02): la UI maneja Looks homogeneos sin importar
    su origen."""
    tipo: str        # "escena" | "pelicula" (solo para mensajes)
    slug: str        # sufijo del archivo de salida
    etiqueta: str    # nombre visible
    xmp_raw: Path
    xmp_jpg: Path

    def xmp_para(self, entrada: Path) -> Path:
        tipo = entrada.suffix.lower()
        return self.xmp_raw if tipo in EXT_RAW else self.xmp_jpg


def look_escena(nombre: str) -> Look:
    return Look(tipo="escena", slug=nombre, etiqueta=nombre,
                xmp_raw=DIR_PRESETS / f"{nombre}_raw.xmp",
                xmp_jpg=DIR_PRESETS / f"{nombre}_jpg.xmp")


def slug_pelicula(nombre: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in nombre.lower()).strip("-")


def look_pelicula(nombre_visible: str, ruta_relativa: str) -> Look:
    """Genera (con cache en disco) el par de XMP de una pelicula y devuelve su Look."""
    DIR_XMP_PELICULAS.mkdir(parents=True, exist_ok=True)
    slug = slug_pelicula(nombre_visible)
    xmp_raw = DIR_XMP_PELICULAS / f"{slug}_raw.xmp"
    xmp_jpg = DIR_XMP_PELICULAS / f"{slug}_jpg.xmp"
    peliculas.construir_xmps_pelicula(ruta_relativa, xmp_raw, xmp_jpg)
    return Look(tipo="pelicula", slug=slug, etiqueta=nombre_visible,
                xmp_raw=xmp_raw, xmp_jpg=xmp_jpg)


def modulos_de_look(look: Look, entrada: Path) -> list[str]:
    """Traduce los modulos que se van a aplicar a nombres legibles, calculado
    al instante desde el Look — sin esperar a darktable (Planning 04, D2). El
    orden sigue el pipeline real: ver ensamblar_escena() en presets.py y
    construir_xmps_pelicula() en peliculas.py."""
    es_raw = entrada.suffix.lower() in EXT_RAW
    modulos = []
    if es_raw:
        modulos.append("Reducción de ruido")

    if look.tipo == "pelicula":
        modulos.append("Ecualizador de tono")
        modulos.append("Contraste local")
        if es_raw:
            modulos.append("Mapeo de tonos")
        modulos.append(f"Película: {look.etiqueta}")
        return modulos

    escena = PRESETS.get(look.slug)
    if escena is None:
        return modulos

    if escena.haze:
        modulos.append("Eliminación de neblina")
    if escena.te:
        modulos.append("Ecualizador de tono")
    if escena.diffuse:
        modulos.append("Contraste local")
    if escena.velvia:
        modulos.append("Velvia (saturación selectiva)")
    modulos.append("Balance de color")  # incondicional: ensamblar_escena lo agrega siempre
    if es_raw:
        modulos.append("Mapeo de tonos")
    return modulos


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


def _mensaje_con_aviso(salida: Path, tamano: Tamano) -> str:
    """Nombre de archivo + aviso si la fuente es menor al objetivo de redes
    (nunca se escala hacia arriba — ver politica de resolucion en README)."""
    mensaje = salida.name
    if tamano.ancho:  # modo social: verificar que la fuente alcanzo el objetivo
        dims = dimensiones_jpg(salida)
        if dims and max(dims) < LADO_LARGO_REDES:
            mensaje += (f"  [AVISO: {dims[0]}x{dims[1]} — la foto original es "
                        f"menor al objetivo de redes; se exporto sin ampliar]")
    return mensaje


def _flags_comunes(tamano: Tamano, configdir: str) -> list[str]:
    """Flags de darktable-cli compartidas por procesar_imagen() y
    _ejecutar_grupo() (SPEC-S09-H06, DIF-04-09): ambas invocan el mismo
    binario con la misma politica de resolucion/calidad/color, solo cambia
    el modo (archivo vs carpeta) y las rutas que lo preceden en el comando."""
    flags_formato = [] if tamano.formato == "jpg" else ["--out-ext", tamano.formato]
    return [
        "--width", str(tamano.ancho),
        "--height", str(tamano.alto),
        # Politica de resolucion: NUNCA escalar hacia arriba — inventar pixeles
        # degrada la calidad. Si la fuente es menor al objetivo, se exporta tal
        # cual y se avisa (ver chequeo post-export).
        "--upscale", "false",
        *flags_formato,
        "--core",
        "--configdir", configdir,
        "--library", ":memory:",
        "--conf", f"plugins/imageio/format/jpeg/quality={tamano.calidad}",
        "--conf", "plugins/darkroom/workflow=scene-referred (sigmoid)",
        "--conf", f"plugins/darkroom/lut3d/def_path={DIR_LUTS}",
        "--conf", "opencl=FALSE",
    ]


def procesar_imagen(entrada: Path, salida: Path, look: Look, hilos_omp: int,
                    tamano: Tamano, darktable_cli: Path) -> tuple[Path, bool, str]:
    # Normalizado a la extension real que va a producir (SPEC-S08-G04): si el
    # llamador paso una extension que no coincide con tamano.formato, se
    # corrige aqui para no terminar buscando el archivo con el nombre
    # equivocado y reportando fallo sobre un proceso que si funciono.
    if tamano.formato != "jpg":
        salida = salida.with_suffix(f".{tamano.formato}")

    if salida.exists():
        return entrada, True, "ya existia (omitida)"

    configdir = tempfile.mkdtemp(prefix="dt_zeroclick_")
    # darktable-cli AGREGA --out-ext al nombre dado, no lo reemplaza (Planning
    # 04, spike): "foto" + --out-ext png -> "foto.png", nunca "foto.png.png".
    argumento_salida = salida if tamano.formato == "jpg" else salida.with_suffix("")

    comando = [
        str(darktable_cli),
        str(entrada),
        str(look.xmp_para(entrada)),
        str(argumento_salida),
        *_flags_comunes(tamano, configdir),
    ]
    env = os.environ | {"OMP_NUM_THREADS": str(hilos_omp)}

    inicio = time.monotonic()
    try:
        resultado = subprocess.run(comando, capture_output=True, text=True,
                                   env=env, timeout=TIMEOUT_POR_FOTO_SEGUNDOS)
        duracion = time.monotonic() - inicio
        if resultado.returncode != 0 or not salida.exists():
            detalle = resultado.stderr.strip().splitlines()
            mensaje = detalle[-1] if detalle else "error desconocido"
            # Se registra el comando completo: sin el, reproducir el fallo a mano
            # obliga a reconstruir ~15 flags leyendo el codigo (AUDIT_11).
            logger.error(
                "darktable-cli fallo en %.1fs (codigo %s) para %s: %s | comando: %s",
                duracion, resultado.returncode, entrada.name, mensaje,
                " ".join(comando),
            )
            return entrada, False, mensaje
        mensaje = _mensaje_con_aviso(salida, tamano)
        # INFO, no DEBUG: generar_preview() llama aqui directo sin pasar por
        # ejecutar_lote(), asi que a nivel DEBUG los previews — la invocacion mas
        # frecuente de darktable en la app — no dejaban ningun rastro (AUDIT_11).
        logger.info("darktable-cli OK en %.1fs para %s", duracion, entrada.name)
        return entrada, True, mensaje
    except subprocess.TimeoutExpired:
        mensaje = f"timeout ({TIMEOUT_POR_FOTO_SEGUNDOS // 60} min)"
        logger.error("darktable-cli %s para %s", mensaje, entrada.name)
        return entrada, False, mensaje
    finally:
        shutil.rmtree(configdir, ignore_errors=True)


def _ejecutar_grupo(
    grupo: list[tuple[Path, Path, Look]], tamano: Tamano, darktable_cli: Path, hilos_omp: int,
) -> list[tuple[Path, bool, str]]:
    """Procesa fotos que comparten look en UNA sola invocacion de darktable-cli
    en modo carpeta (SPEC-S08-G03): sidecars `<archivo>.<ext>.xmp` por foto en
    una carpeta temporal, en vez de un proceso por foto. Amortiza el arranque
    del binario (~6.5-7.5s) a ~3.4s marginales por foto adicional en el mismo
    grupo (Planning 04, spike; confirmado en el spike propio de este SPEC:
    misma foto duplicada con sidecars 'natural' y 'bn' en una sola invocacion
    produjo una salida a color y otra en blanco y negro — sin contaminacion
    cruzada entre fotos del mismo grupo).

    darktable nombra la salida como `<nombre-sin-extension-original>.<out-ext-
    o-jpg>` (verificado empiricamente: distinto del modo de un solo archivo,
    que AGREGA la extension en vez de reemplazarla). Devuelve (entrada, exito,
    mensaje) por foto, en el mismo orden y contrato que procesar_imagen(),
    aunque el proceso corra una sola vez para todo el grupo."""
    resultados: dict[Path, tuple[Path, bool, str]] = {}
    pendientes: list[tuple[Path, Path, Look]] = []

    for entrada, salida, look in grupo:
        salida_norm = (salida.with_suffix(f".{tamano.formato}")
                       if tamano.formato != "jpg" else salida)
        if salida_norm.exists():
            resultados[entrada] = (entrada, True, "ya existia (omitida)")
        else:
            pendientes.append((entrada, salida_norm, look))

    if not pendientes:
        return [resultados[e] for e, _s, _lk in grupo]

    # Todo lo que sigue vive bajo dir_grupo (symlinks, sidecars, salidas ya
    # renderizadas): el try/finally envolvente asegura que se limpie pase lo
    # que pase, incluso si falla la preparacion de una foto puntual (XMP
    # faltante, symlink) o el movido final — no solo cuando todo sale bien
    # (AUDIT_12, DEFECTO de higiene de temporales).
    dir_grupo = Path(tempfile.mkdtemp(prefix="dt_zeroclick_grupo_"))
    try:
        dir_entrada = dir_grupo / "entrada"
        dir_salida_tmp = dir_grupo / "salida"
        dir_entrada.mkdir()
        dir_salida_tmp.mkdir()

        # Nombre temporal unico por indice: evita colisiones si dos fotos de
        # carpetas distintas comparten el mismo nombre de archivo.
        nombres: dict[str, tuple[Path, Path]] = {}
        for i, (entrada, salida_norm, look) in enumerate(pendientes):
            temp_stem = f"{i:04d}_{entrada.stem}"
            (dir_entrada / f"{temp_stem}{entrada.suffix}").symlink_to(entrada)
            xmp_origen = look.xmp_para(entrada)
            (dir_entrada / f"{temp_stem}{entrada.suffix}.xmp").write_bytes(xmp_origen.read_bytes())
            nombres[temp_stem] = (entrada, salida_norm)

        configdir = tempfile.mkdtemp(prefix="dt_zeroclick_")
        comando = [
            str(darktable_cli),
            str(dir_entrada),
            str(dir_salida_tmp),
            *_flags_comunes(tamano, configdir),
        ]
        env = os.environ | {"OMP_NUM_THREADS": str(hilos_omp)}

        inicio = time.monotonic()
        mensaje_error_grupo = "no se genero el archivo de salida"
        timeout_grupo = TIMEOUT_POR_FOTO_SEGUNDOS * len(pendientes)
        try:
            resultado = subprocess.run(comando, capture_output=True, text=True, env=env,
                                       timeout=timeout_grupo)
            duracion = time.monotonic() - inicio
            if resultado.returncode != 0:
                detalle = resultado.stderr.strip().splitlines()
                mensaje_error_grupo = detalle[-1] if detalle else "error desconocido"
                logger.error(
                    "darktable-cli (grupo de %d) fallo en %.1fs (codigo %s): %s | comando: %s",
                    len(pendientes), duracion, resultado.returncode, mensaje_error_grupo,
                    " ".join(comando),
                )
            else:
                logger.info("darktable-cli (grupo de %d) OK en %.1fs", len(pendientes), duracion)
        except subprocess.TimeoutExpired:
            mensaje_error_grupo = f"timeout ({timeout_grupo // 60} min)"
            logger.error("darktable-cli (grupo de %d) timeout para %s", len(pendientes),
                         ", ".join(e.name for e, _s, _lk in pendientes))
        finally:
            shutil.rmtree(configdir, ignore_errors=True)

        for temp_stem, (entrada, salida_norm) in nombres.items():
            producido = dir_salida_tmp / f"{temp_stem}.{tamano.formato}"
            if producido.exists():
                salida_norm.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(producido), str(salida_norm))
                resultados[entrada] = (entrada, True, _mensaje_con_aviso(salida_norm, tamano))
            else:
                resultados[entrada] = (entrada, False, mensaje_error_grupo)

        return [resultados[e] for e, _s, _lk in grupo]
    finally:
        shutil.rmtree(dir_grupo, ignore_errors=True)


def ejecutar_lote(
    trabajos: list[tuple[Path, Path, Look]], tamano: Tamano, darktable_cli: Path,
    al_completar: Callable[[Path, bool, str], None] | None = None,
) -> tuple[int, int]:
    """trabajos: lista de (entrada, salida, look). Devuelve (ok, errores).

    Agrupa los trabajos por look.slug (SPEC-S08-G03): cada grupo se procesa en
    una sola invocacion de darktable-cli (ver _ejecutar_grupo), y MAX_WORKERS
    paraleliza entre grupos (looks distintos), no entre fotos de un mismo
    grupo. Si se pasa al_completar, se invoca por cada trabajo terminado
    (permite a la UI reflejar progreso sin depender de la salida por stdout)."""
    hilos_omp = max(1, (os.cpu_count() or 4) // MAX_WORKERS)
    inicio = time.monotonic()
    ok = errores = 0
    logger.info("Iniciando lote de %d trabajos", len(trabajos))

    grupos: dict[str, list[tuple[Path, Path, Look]]] = {}
    for trabajo in trabajos:
        grupos.setdefault(trabajo[2].slug, []).append(trabajo)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futuros = [executor.submit(_ejecutar_grupo, grupo, tamano, darktable_cli, hilos_omp)
                   for grupo in grupos.values()]
        for futuro in futuros:
            for entrada, exito, mensaje in futuro.result():
                if exito:
                    ok += 1
                    logger.info("[OK]    %s -> %s", entrada.name, mensaje)
                else:
                    errores += 1
                    logger.error("[ERROR] %s: %s", entrada.name, mensaje)
                if al_completar is not None:
                    al_completar(entrada, exito, mensaje)
    duracion = time.monotonic() - inicio
    logger.info("Finalizado en %.1fs: %d correctas, %d con error.", duracion, ok, errores)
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
        print(f"Faltan XMP de: {', '.join(faltantes)}. Ejecuta: python3 -m model.presets")
        return False
    return True


# --- subcomandos ---

def cmd_lista() -> int:
    print("Escenas disponibles (optimizadas para Instagram/TikTok):\n")
    for nombre, escena in PRESETS.items():
        print(f"  {nombre:12s} {escena.desc}")
    return 0


def cmd_peliculas() -> int:
    todas = peliculas.listar_peliculas()
    if not todas:
        print(f"No hay LUTs en {DIR_LUTS}. Coloca alli .png/.cube/.3dl.")
        return 1
    print(f"{len(todas)} peliculas en luts/ "
          f"(usa: python3 -m model.orquestador --pelicula \"nombre\"):\n")
    for nombre in todas:
        marca = "  *" if nombre in peliculas.CURADAS else "   "
        print(f"{marca} {nombre}")
    print("\n  * = seleccion curada para agua/aventura")
    return 0


def cmd_previews(muestra: Path, looks: list[Look], subdir: str, tamano: Tamano,
                 darktable_cli: Path, contexto: str = "") -> int:
    dir_previews = DIR_SALIDA / subdir
    dir_previews.mkdir(parents=True, exist_ok=True)
    trabajos = [(muestra, dir_previews / f"{muestra.stem}__{lk.slug}.jpg", lk)
                for lk in looks]
    print(f"Generando {len(trabajos)} previews {contexto}de {muestra.name}...\n")
    _, errores = ejecutar_lote(trabajos, tamano, darktable_cli)
    print(f"Previews en: {dir_previews}")
    return 1 if errores else 0


def cmd_lote(archivos: list[Path], look: Look, tamano: Tamano, darktable_cli: Path) -> int:
    DIR_SALIDA.mkdir(parents=True, exist_ok=True)
    trabajos = [(a, DIR_SALIDA / f"{a.stem}_{look.slug}.jpg", look)
                for a in archivos]
    modo = "resolucion completa" if tamano is COMPLETO else "1080x1920 para redes"
    print(f"Procesando {len(trabajos)} imagenes con la {look.tipo} "
          f"'{look.etiqueta}' ({modo})...\n")
    _, errores = ejecutar_lote(trabajos, tamano, darktable_cli)
    print(f"Salida: {DIR_SALIDA}")
    return 1 if errores else 0


def main() -> int:
    configurar_logging()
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
        return cmd_lista()
    if args.peliculas:
        return cmd_peliculas()

    # Todo lo que sigue de aqui en adelante procesa fotos: resolver darktable-cli
    # una sola vez, con fallo explicito y guiado si no esta instalado (SPEC-S02-A2).
    resultado_dt = detectar_darktable()
    if isinstance(resultado_dt, Failure):
        print(f"ERROR CRITICO: {resultado_dt.error}")
        return 1
    assert isinstance(resultado_dt, Success)
    darktable_cli = resultado_dt.valor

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
        return cmd_previews(muestra, [look_escena(n) for n in PRESETS],
                            "previews", tamano, darktable_cli)

    if args.previews_peliculas is not None:
        muestra = resolver_muestra(args.previews_peliculas)
        if muestra is None:
            print(f"No existe esa foto en {DIR_ENTRADA}")
            return 1
        looks = []
        for nombre in peliculas.CURADAS:
            resultado, ambiguos = peliculas.resolver_pelicula(nombre)
            if resultado is None:
                print(f"  [AVISO] '{nombre}' no encontrada"
                      + (f" (ambigua: {ambiguos[:3]})" if ambiguos else ""))
                continue
            looks.append(look_pelicula(*resultado))
        return cmd_previews(muestra, looks, "previews_peliculas", tamano,
                            darktable_cli, contexto="de pelicula ")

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
        return cmd_lote(archivos, look_pelicula(*resultado), tamano, darktable_cli)

    if args.preset not in PRESETS:
        print(f"Preset desconocido: '{args.preset}'. Usa --lista para verlos.")
        return 1
    if not verificar_presets([args.preset]):
        return 1
    return cmd_lote(archivos, look_escena(args.preset), tamano, darktable_cli)


if __name__ == "__main__":
    sys.exit(main())

"""Tests de orquestador.py (SPEC-S02-A3).

dimensiones_jpg se prueba con JPEGs sinteticos construidos byte a byte, no con
fotos reales: data/fotos_raw/ esta gitignored (contenido personal), asi que un
clon fresco del repo no las tiene. Los bytes sinteticos son validos hasta el
marcador SOF0 (el parser retorna ahi mismo, nunca llega a necesitar datos de
imagen reales)."""

import dataclasses
from pathlib import Path

import pytest

from model import orquestador
from model.orquestador import (
    COMPLETO,
    SOCIAL,
    Look,
    Tamano,
    _flags_comunes,
    dimensiones_jpg,
    ejecutar_lote,
    look_escena,
    modulos_de_look,
    procesar_imagen,
)


def _jpeg_sintetico(ancho: int, alto: int, con_app0: bool = False) -> bytes:
    """SOI [+ APP0 JFIF opcional] + SOF0(baseline) con las dimensiones dadas."""
    partes = [b"\xff\xd8"]  # SOI
    if con_app0:
        # APP0 JFIF: FFE0, longitud=16, "JFIF\0" + 11 bytes de relleno
        partes.append(b"\xff\xe0" + (16).to_bytes(2, "big") + b"JFIF\x00" + b"\x00" * 11)
    # SOF0: FFC0, longitud=17 (precision 1 + alto 2 + ancho 2 + Nf 1 + 3*Nf),
    # precision=8, alto, ancho, 1 componente con 3 bytes de relleno
    sof0 = (b"\xff\xc0" + (17).to_bytes(2, "big") + b"\x08"
            + alto.to_bytes(2, "big") + ancho.to_bytes(2, "big") + b"\x01\x00\x00\x00")
    partes.append(sof0)
    return b"".join(partes)


def test_dimensiones_jpg_lee_sof0_simple(tmp_path):
    archivo = tmp_path / "foto.jpg"
    archivo.write_bytes(_jpeg_sintetico(1080, 1920))
    assert dimensiones_jpg(archivo) == (1080, 1920)


def test_dimensiones_jpg_salta_marcador_app0_antes_del_sof0(tmp_path):
    archivo = tmp_path / "foto.jpg"
    archivo.write_bytes(_jpeg_sintetico(640, 360, con_app0=True))
    assert dimensiones_jpg(archivo) == (640, 360)


def test_dimensiones_jpg_archivo_no_jpeg_devuelve_none(tmp_path):
    archivo = tmp_path / "no_es_foto.jpg"
    archivo.write_bytes(b"esto no es un jpeg en absoluto")
    assert dimensiones_jpg(archivo) is None


def test_dimensiones_jpg_archivo_truncado_devuelve_none(tmp_path):
    archivo = tmp_path / "truncado.jpg"
    archivo.write_bytes(b"\xff\xd8\xff\xe0\x00")  # SOI + inicio de APP0 sin cuerpo
    assert dimensiones_jpg(archivo) is None


def test_dimensiones_jpg_archivo_inexistente_devuelve_none(tmp_path):
    assert dimensiones_jpg(tmp_path / "no_existe.jpg") is None


def test_tamano_es_inmutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        SOCIAL.ancho = 500  # type: ignore[misc]


def test_social_y_completo_tienen_los_valores_documentados():
    assert SOCIAL == Tamano(ancho=1080, alto=1920, calidad=88)
    assert COMPLETO == Tamano(ancho=0, alto=0, calidad=95)


def test_look_xmp_para_distingue_raw_de_jpg(tmp_path):
    xmp_raw = tmp_path / "escena_raw.xmp"
    xmp_jpg = tmp_path / "escena_jpg.xmp"
    look = Look(tipo="escena", slug="escena", etiqueta="Escena",
                xmp_raw=xmp_raw, xmp_jpg=xmp_jpg)

    assert look.xmp_para(Path("foto.CR2")) == xmp_raw
    assert look.xmp_para(Path("foto.jpg")) == xmp_jpg
    assert look.xmp_para(Path("foto.JPEG")) == xmp_jpg


def test_look_escena_construye_rutas_esperadas():
    look = look_escena("natural")
    assert look.tipo == "escena"
    assert look.slug == "natural"
    assert look.xmp_raw.name == "natural_raw.xmp"
    assert look.xmp_jpg.name == "natural_jpg.xmp"


def _ejecutar_grupo_falso(resultados_por_nombre):
    """_ejecutar_grupo() falso (SPEC-S08-G03): ejecutar_lote() ya no llama a
    procesar_imagen() directo por cada foto, sino que agrupa por look.slug y
    delega en _ejecutar_grupo() una vez por grupo — este stub reemplaza esa
    delegacion para aislar la logica de agrupacion/logging de ejecutar_lote()
    de la invocacion real a darktable-cli (que _ejecutar_grupo() prueba aparte)."""
    def _grupo(grupo, tamano, darktable_cli, hilos_omp):
        return [(entrada, *resultados_por_nombre[entrada.name]) for entrada, _s, _lk in grupo]

    return _grupo


def test_ejecutar_lote_invoca_al_completar_por_cada_trabajo(tmp_path, monkeypatch):
    """La UI necesita progreso incremental, no solo el resumen final por stdout."""
    monkeypatch.setattr(orquestador, "_ejecutar_grupo", _ejecutar_grupo_falso({
        "a.jpg": (True, "detalle"),
        "falla.jpg": (False, "detalle"),
    }))

    look = look_escena("natural")
    trabajos = [
        (tmp_path / "a.jpg", tmp_path / "a_out.jpg", look),
        (tmp_path / "falla.jpg", tmp_path / "falla_out.jpg", look),
    ]
    llamadas = []

    ok, errores = ejecutar_lote(
        trabajos, SOCIAL, Path("/usr/bin/darktable-cli"),
        al_completar=lambda entrada, exito, mensaje: llamadas.append((entrada, exito, mensaje)),
    )

    assert (ok, errores) == (1, 1)
    assert len(llamadas) == 2
    resultados = {c[0].name: c[1] for c in llamadas}
    assert resultados == {"a.jpg": True, "falla.jpg": False}


def test_ejecutar_lote_sin_al_completar_no_falla(tmp_path, monkeypatch):
    monkeypatch.setattr(orquestador, "_ejecutar_grupo", _ejecutar_grupo_falso({
        "a.jpg": (True, "detalle"),
    }))

    look = look_escena("natural")
    trabajos = [(tmp_path / "a.jpg", tmp_path / "a_out.jpg", look)]

    ok, errores = ejecutar_lote(trabajos, SOCIAL, Path("/usr/bin/darktable-cli"))

    assert (ok, errores) == (1, 0)


def test_ejecutar_lote_registra_en_el_logger(tmp_path, monkeypatch, caplog):
    """SPEC-S08-G01: el registro de fondo no depende de que alguien haya
    visto stdout en el momento — debe quedar en el logger 'zeroclick'."""
    monkeypatch.setattr(orquestador, "_ejecutar_grupo", _ejecutar_grupo_falso({
        "a.jpg": (True, "detalle"),
        "falla.jpg": (False, "detalle"),
    }))

    look = look_escena("natural")
    trabajos = [
        (tmp_path / "a.jpg", tmp_path / "a_out.jpg", look),
        (tmp_path / "falla.jpg", tmp_path / "falla_out.jpg", look),
    ]

    with caplog.at_level("INFO", logger="zeroclick"):
        ejecutar_lote(trabajos, SOCIAL, Path("/usr/bin/darktable-cli"))

    mensajes = [r.message for r in caplog.records]
    assert any("a.jpg" in m for m in mensajes)
    assert any("falla.jpg" in m for m in mensajes)
    assert any(r.levelname == "ERROR" for r in caplog.records)


def test_ejecutar_lote_agrupa_por_look_una_invocacion_por_grupo(tmp_path, monkeypatch):
    """SPEC-S08-G03: 3 fotos con 2 looks distintos (2+1) producen exactamente 2
    invocaciones de _ejecutar_grupo(), no 3 — MAX_WORKERS sigue paralelizando
    entre grupos (looks distintos), no entre fotos de un mismo grupo."""
    llamadas_grupo = []

    def _ejecutar_grupo_falso(grupo, tamano, darktable_cli, hilos_omp):
        llamadas_grupo.append(sorted(e.name for e, _s, _lk in grupo))
        return [(entrada, True, "ok") for entrada, _salida, _look in grupo]

    monkeypatch.setattr(orquestador, "_ejecutar_grupo", _ejecutar_grupo_falso)

    look_x = look_escena("natural")
    look_y = look_escena("oceano")
    trabajos = [
        (tmp_path / "a.jpg", tmp_path / "a_out.jpg", look_x),
        (tmp_path / "b.jpg", tmp_path / "b_out.jpg", look_y),
        (tmp_path / "c.jpg", tmp_path / "c_out.jpg", look_x),
    ]

    ok, errores = ejecutar_lote(trabajos, SOCIAL, Path("/usr/bin/darktable-cli"))

    assert (ok, errores) == (3, 0)
    assert len(llamadas_grupo) == 2
    assert sorted(llamadas_grupo) == [["a.jpg", "c.jpg"], ["b.jpg"]]


def _stub_subprocess_ok(salida: Path):
    """subprocess.run falso que simula un darktable-cli exitoso."""
    class _Resultado:
        returncode = 0
        stderr = ""

    def _run(*args, **kwargs):
        salida.write_bytes(b"jpeg-falso")
        return _Resultado()

    return _run


def test_procesar_imagen_registra_exito_a_nivel_info(tmp_path, monkeypatch, caplog):
    """AUDIT_11 / DEFECTO-01: el criterio de aceptacion de SPEC-S08-G01 dice que
    procesar_imagen deja registro info/error *segun el resultado*. El camino de
    exito usaba logger.debug, que el nivel INFO por defecto de
    configurar_logging() descarta: una exportacion correcta no dejaba rastro.

    Importa que sea INFO y no DEBUG porque generar_preview() llama a
    procesar_imagen() directo, sin pasar por ejecutar_lote(): sin esto, los
    previews (la invocacion mas frecuente de darktable en la app) eran
    invisibles en el log."""
    entrada = tmp_path / "foto.jpg"
    entrada.write_bytes(b"origen")
    salida = tmp_path / "salida.jpg"
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_ok(salida))

    with caplog.at_level("INFO", logger="zeroclick"):
        _, exito, _ = procesar_imagen(entrada, salida, look, 2, COMPLETO,
                                      Path("/usr/bin/darktable-cli"))

    assert exito
    registros_info = [r for r in caplog.records if r.levelname == "INFO"]
    assert registros_info, "un procesar_imagen exitoso no dejo ningun registro INFO"
    assert any("foto.jpg" in r.getMessage() for r in registros_info)


def test_procesar_imagen_registra_el_comando_al_fallar(tmp_path, monkeypatch, caplog):
    """AUDIT_11 / DEFECTO-03: el Planning 04 pedia registrar el comando de cada
    invocacion. Sin el, reproducir a mano un fallo obliga a leer el codigo para
    reconstruir los ~15 flags que se le pasaron a darktable-cli."""
    entrada = tmp_path / "foto.jpg"
    entrada.write_bytes(b"origen")
    salida = tmp_path / "salida.jpg"  # nunca se crea: simula el fallo
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    class _Resultado:
        returncode = 1
        stderr = "error simulado de darktable"

    monkeypatch.setattr(orquestador.subprocess, "run", lambda *a, **k: _Resultado())

    with caplog.at_level("INFO", logger="zeroclick"):
        _, exito, _ = procesar_imagen(entrada, salida, look, 2, COMPLETO,
                                      Path("/usr/bin/darktable-cli"))

    assert not exito
    errores = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert errores, "un fallo no dejo registro ERROR"
    assert any("--configdir" in m for m in errores), (
        "el registro de error no incluye el comando ejecutado"
    )


# --- SPEC-S08-G02: modulos_de_look ---

def test_modulos_de_look_escena_con_haze_incluye_eliminacion_de_neblina():
    """'oceano' tiene haze=0.25 (activo)."""
    modulos = modulos_de_look(look_escena("oceano"), Path("foto.jpg"))
    assert "Eliminación de neblina" in modulos


def test_modulos_de_look_escena_sin_haze_no_incluye_eliminacion_de_neblina():
    """'dorado' tiene haze=0.0 (desactivado a proposito, ver presets.py)."""
    modulos = modulos_de_look(look_escena("dorado"), Path("foto.jpg"))
    assert "Eliminación de neblina" not in modulos


def test_modulos_de_look_escena_sin_velvia_no_incluye_velvia():
    """'bn' (blanco y negro) tiene velvia=0.0: no tiene sentido saturar selectivamente."""
    modulos = modulos_de_look(look_escena("bn"), Path("foto.jpg"))
    assert not any("Velvia" in m for m in modulos)


def test_modulos_de_look_dos_escenas_con_distinta_combinacion_dan_listas_distintas():
    modulos_oceano = modulos_de_look(look_escena("oceano"), Path("foto.jpg"))
    modulos_dorado = modulos_de_look(look_escena("dorado"), Path("foto.jpg"))
    assert modulos_oceano != modulos_dorado


def test_modulos_de_look_balance_de_color_siempre_presente_en_escenas():
    """colorbalancergb corre incondicional para toda escena (ensamblar_escena
    lo agrega sin 'if'), incluso si cb={} — nunca deberia faltar en la lista."""
    for slug in ("natural", "oceano", "dorado", "bn"):
        modulos = modulos_de_look(look_escena(slug), Path("foto.jpg"))
        assert "Balance de color" in modulos, f"falta en '{slug}': {modulos}"


def test_modulos_de_look_raw_suma_reduccion_de_ruido_y_mapeo_de_tonos():
    modulos_jpg = modulos_de_look(look_escena("natural"), Path("foto.jpg"))
    modulos_raw = modulos_de_look(look_escena("natural"), Path("foto.CR2"))

    assert "Reducción de ruido" not in modulos_jpg
    assert "Mapeo de tonos" not in modulos_jpg
    assert "Reducción de ruido" in modulos_raw
    assert "Mapeo de tonos" in modulos_raw


def test_modulos_de_look_pelicula_menciona_su_nombre_sin_color_propio(tmp_path):
    """Las peliculas no llevan velvia ni balance de color: el color debe salir
    puro del stock de la propia pelicula (ver construir_xmps_pelicula)."""
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="pelicula", slug="ektar-100", etiqueta="Kodak Ektar 100",
                xmp_raw=xmp, xmp_jpg=xmp)

    modulos = modulos_de_look(look, Path("foto.jpg"))

    assert any("Ektar" in m for m in modulos)
    assert not any("Velvia" in m or "Balance de color" in m for m in modulos)


def test_modulos_de_look_look_desconocido_no_revienta(tmp_path):
    """Un slug que no existe en PRESETS (dato corrupto o futuro) no debe lanzar
    KeyError: mejor una lista vacia o generica que romper el visor."""
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="no-existe-este-slug", etiqueta="Rara",
                xmp_raw=xmp, xmp_jpg=xmp)

    modulos = modulos_de_look(look, Path("foto.jpg"))

    assert isinstance(modulos, list)


# --- SPEC-S08-G04: Tamano.formato + procesar_imagen multi-formato ---

def test_tamano_formato_default_es_jpg():
    assert Tamano(ancho=1, alto=1, calidad=1).formato == "jpg"


# --- SPEC-S09-H05 (DIF-04-10): Tamano.formato validado en __post_init__ ---

def test_tamano_formato_valido_no_lanza():
    for formato in ("jpg", "png", "tif"):
        Tamano(ancho=1, alto=1, calidad=1, formato=formato)


def test_tamano_formato_invalido_lanza_value_error():
    """Falla temprano y claro en el constructor (Regla 7 de CLAUDE.md), en vez
    de fallar tarde con un ValueError críptico de Path.with_suffix() al
    invocar procesar_imagen()."""
    import pytest
    with pytest.raises(ValueError, match="formato"):
        Tamano(ancho=1, alto=1, calidad=1, formato="tiff")


# --- SPEC-S09-H06 (DIF-04-09): _flags_comunes deduplica procesar_imagen/_ejecutar_grupo ---

def test_flags_comunes_formato_jpg_sin_out_ext():
    tamano = Tamano(ancho=100, alto=200, calidad=90)
    flags = _flags_comunes(tamano, "/tmp/configdir_falso")

    assert "--out-ext" not in flags
    assert flags[flags.index("--width") + 1] == "100"
    assert flags[flags.index("--height") + 1] == "200"
    assert flags[flags.index("--configdir") + 1] == "/tmp/configdir_falso"
    assert flags[flags.index("--library") + 1] == ":memory:"
    assert "opencl=FALSE" in flags


def test_flags_comunes_formato_no_jpg_incluye_out_ext():
    tamano = Tamano(ancho=100, alto=200, calidad=90, formato="png")
    flags = _flags_comunes(tamano, "/tmp/configdir_falso")

    assert flags[flags.index("--out-ext") + 1] == "png"


def test_flags_comunes_usa_calidad_y_lut3d_del_tamano():
    tamano = Tamano(ancho=1, alto=1, calidad=77)
    flags = _flags_comunes(tamano, "/tmp/configdir_falso")

    assert f"plugins/imageio/format/jpeg/quality={tamano.calidad}" in flags
    assert any(f.startswith("plugins/darkroom/lut3d/def_path=") for f in flags)


def _stub_subprocess_graba_comando(comandos_capturados):
    """subprocess.run falso: registra el comando y crea el archivo que
    darktable-cli habria producido (agregando la extension al arg de salida,
    nunca reemplazandola — ver Planning 04, spike)."""
    class _Resultado:
        returncode = 0
        stderr = ""

    def _run(comando, **kwargs):
        comandos_capturados.append(comando)
        idx_salida = comando.index("--width") - 1  # justo antes de --width
        base = comando[idx_salida]
        if "--out-ext" in comando:
            ext = comando[comando.index("--out-ext") + 1]
            Path(f"{base}.{ext}").write_bytes(b"resultado")
        else:
            Path(base).write_bytes(b"resultado")
        return _Resultado()

    return _run


def test_procesar_imagen_formato_default_no_pasa_out_ext(tmp_path, monkeypatch):
    """Comportamiento default (formato='jpg') identico al actual: sin --out-ext,
    la ruta de salida se usa tal cual la paso el llamador."""
    entrada = tmp_path / "foto.jpg"
    entrada.write_bytes(b"origen")
    salida = tmp_path / "salida.jpg"
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    comandos = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_graba_comando(comandos))

    _, exito, mensaje = procesar_imagen(entrada, salida, look, 2, COMPLETO,
                                        Path("/usr/bin/darktable-cli"))

    assert exito
    assert mensaje == "salida.jpg"
    assert "--out-ext" not in comandos[0]
    assert comandos[0][3] == str(salida)


def test_procesar_imagen_formato_png_pasa_out_ext_y_arma_ruta_sin_extension(tmp_path, monkeypatch):
    entrada = tmp_path / "foto.jpg"
    entrada.write_bytes(b"origen")
    salida = tmp_path / "salida.png"
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    comandos = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_graba_comando(comandos))

    tamano_png = Tamano(ancho=800, alto=800, calidad=90, formato="png")
    _, exito, mensaje = procesar_imagen(entrada, salida, look, 2, tamano_png,
                                        Path("/usr/bin/darktable-cli"))

    assert exito
    assert mensaje == "salida.png"
    comando = comandos[0]
    assert comando[comando.index("--out-ext") + 1] == "png"
    # darktable agrega la extension, no la reemplaza: el argumento de salida
    # que se le pasa NO debe llevar ".png" ya puesto (si no, quedaria "salida.png.png")
    assert not comando[3].endswith(".png")


def test_procesar_imagen_normaliza_extension_de_salida_al_formato_pedido(tmp_path, monkeypatch):
    """Si el llamador pasa una extension que no coincide con tamano.formato,
    procesar_imagen la corrige — evita buscar el archivo bajo la extension
    equivocada y reportar 'no genero salida' con el proceso ya exitoso."""
    entrada = tmp_path / "foto.jpg"
    entrada.write_bytes(b"origen")
    salida_pedida = tmp_path / "salida.jpg"  # no coincide con formato="png"
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    comandos = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_graba_comando(comandos))

    tamano_png = Tamano(ancho=800, alto=800, calidad=90, formato="png")
    _, exito, mensaje = procesar_imagen(entrada, salida_pedida, look, 2, tamano_png,
                                        Path("/usr/bin/darktable-cli"))

    assert exito
    assert (tmp_path / "salida.png").exists()
    assert mensaje == "salida.png"


# --- SPEC-S08-G03: _ejecutar_grupo (modo carpeta, una invocacion por look) ---

def _stub_subprocess_carpeta_ok(llamadas=None):
    """subprocess.run falso que simula darktable-cli en modo carpeta: por cada
    sidecar <archivo_con_ext>.xmp en el dir de entrada (2do arg posicional),
    escribe <archivo_sin_ext>.<out-ext-o-jpg> en el dir de salida (3er arg
    posicional) — mismo patron de nombres verificado contra darktable-cli real
    en el spike de este SPEC (Planning 04 + verificacion propia Sprint 08)."""
    class _Resultado:
        returncode = 0
        stderr = ""

    def _run(comando, **kwargs):
        if llamadas is not None:
            llamadas.append(comando)
        dir_entrada = Path(comando[1])
        dir_salida = Path(comando[2])
        formato = comando[comando.index("--out-ext") + 1] if "--out-ext" in comando else "jpg"
        for xmp in dir_entrada.glob("*.xmp"):
            nombre_base = Path(xmp.stem).stem  # quita ".xmp" y luego la ext original de la foto
            (dir_salida / f"{nombre_base}.{formato}").write_bytes(b"resultado")
        return _Resultado()

    return _run


def test_ejecutar_grupo_una_sola_invocacion_para_varias_fotos(tmp_path, monkeypatch):
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    grupo = []
    for nombre in ("a.jpg", "b.jpg"):
        f = tmp_path / nombre
        f.write_bytes(b"origen")
        grupo.append((f, tmp_path / f"{f.stem}_out.jpg", look))

    llamadas = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_carpeta_ok(llamadas))

    resultados = orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    assert len(llamadas) == 1  # UNA sola invocacion para las 2 fotos del grupo
    assert len(resultados) == 2
    assert all(exito for _e, exito, _m in resultados)


def test_ejecutar_grupo_usa_xmp_raw_o_jpg_segun_extension_de_cada_foto(tmp_path, monkeypatch):
    """Un grupo puede mezclar RAW y JPG del mismo look: cada sidecar debe usar
    la variante correcta (xmp_raw/xmp_jpg), igual que procesar_imagen()."""
    xmp_raw = tmp_path / "escena_raw.xmp"
    xmp_jpg = tmp_path / "escena_jpg.xmp"
    xmp_raw.write_bytes(b"contenido-raw")
    xmp_jpg.write_bytes(b"contenido-jpg")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp_raw, xmp_jpg=xmp_jpg)

    foto_raw = tmp_path / "foto.CR2"
    foto_raw.write_bytes(b"raw-origen")
    foto_jpg = tmp_path / "foto.jpg"
    foto_jpg.write_bytes(b"jpg-origen")

    grupo = [
        (foto_raw, tmp_path / "raw_out.jpg", look),
        (foto_jpg, tmp_path / "jpg_out.jpg", look),
    ]

    sidecars_vistos = {}

    class _Resultado:
        returncode = 0
        stderr = ""

    def _run(comando, **kwargs):
        dir_entrada = Path(comando[1])
        dir_salida = Path(comando[2])
        for xmp_sidecar in dir_entrada.glob("*.xmp"):
            sidecars_vistos[xmp_sidecar.stem] = xmp_sidecar.read_bytes()
            nombre_base = Path(xmp_sidecar.stem).stem
            (dir_salida / f"{nombre_base}.jpg").write_bytes(b"resultado")
        return _Resultado()

    monkeypatch.setattr(orquestador.subprocess, "run", _run)

    orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    contenidos = list(sidecars_vistos.values())
    assert b"contenido-raw" in contenidos
    assert b"contenido-jpg" in contenidos


def test_ejecutar_grupo_respeta_formato_no_jpg(tmp_path, monkeypatch):
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    foto = tmp_path / "a.jpg"
    foto.write_bytes(b"origen")
    grupo = [(foto, tmp_path / "a_out.jpg", look)]  # llamador pide .jpg, tamano pide png

    llamadas = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_carpeta_ok(llamadas))

    tamano_png = Tamano(ancho=800, alto=800, calidad=90, formato="png")
    resultados = orquestador._ejecutar_grupo(grupo, tamano_png, Path("/usr/bin/darktable-cli"), 2)

    assert "--out-ext" in llamadas[0]
    assert llamadas[0][llamadas[0].index("--out-ext") + 1] == "png"
    entrada, exito, mensaje = resultados[0]
    assert exito
    assert mensaje == "a_out.png"
    assert (tmp_path / "a_out.png").exists()


def test_ejecutar_grupo_omite_fotos_que_ya_existen(tmp_path, monkeypatch):
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    foto_existente = tmp_path / "a.jpg"
    foto_existente.write_bytes(b"origen")
    salida_existente = tmp_path / "a_out.jpg"
    salida_existente.write_bytes(b"ya estaba")

    foto_nueva = tmp_path / "b.jpg"
    foto_nueva.write_bytes(b"origen")

    grupo = [
        (foto_existente, salida_existente, look),
        (foto_nueva, tmp_path / "b_out.jpg", look),
    ]

    llamadas = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_carpeta_ok(llamadas))

    resultados = orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    resultados_por_nombre = {e.name: (exito, mensaje) for e, exito, mensaje in resultados}
    assert resultados_por_nombre["a.jpg"] == (True, "ya existia (omitida)")
    assert resultados_por_nombre["b.jpg"][0] is True
    assert len(llamadas) == 1  # la que ya existia no debia entrar a la invocacion


def test_ejecutar_grupo_todas_las_fotos_ya_existen_no_invoca_darktable(tmp_path, monkeypatch):
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    foto = tmp_path / "a.jpg"
    foto.write_bytes(b"origen")
    salida = tmp_path / "a_out.jpg"
    salida.write_bytes(b"ya estaba")

    llamadas = []
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_carpeta_ok(llamadas))

    resultados = orquestador._ejecutar_grupo(
        [(foto, salida, look)], SOCIAL, Path("/usr/bin/darktable-cli"), 2
    )

    assert resultados == [(foto, True, "ya existia (omitida)")]
    assert llamadas == []


def test_ejecutar_grupo_reporta_fallo_por_foto_si_no_se_genera_su_archivo(tmp_path, monkeypatch):
    """Si darktable-cli termina pero no genero el archivo esperado de UNA foto
    del grupo (p. ej. un XMP corrupto puntual), esa foto reporta fallo sin
    arrastrar a las demas del mismo grupo."""
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    foto_ok = tmp_path / "ok.jpg"
    foto_ok.write_bytes(b"origen")
    foto_falla = tmp_path / "falla.jpg"
    foto_falla.write_bytes(b"origen")

    grupo = [
        (foto_ok, tmp_path / "ok_out.jpg", look),
        (foto_falla, tmp_path / "falla_out.jpg", look),
    ]

    class _Resultado:
        returncode = 0
        stderr = "aviso sin importancia"

    def _run(comando, **kwargs):
        dir_entrada = Path(comando[1])
        dir_salida = Path(comando[2])
        for xmp_sidecar in dir_entrada.glob("*.xmp"):
            nombre_base = Path(xmp_sidecar.stem).stem
            if "falla" in nombre_base:
                continue  # simula que esta foto puntual no se genero
            (dir_salida / f"{nombre_base}.jpg").write_bytes(b"resultado")
        return _Resultado()

    monkeypatch.setattr(orquestador.subprocess, "run", _run)

    resultados = orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    resultados_por_nombre = {e.name: exito for e, exito, _m in resultados}
    assert resultados_por_nombre == {"ok.jpg": True, "falla.jpg": False}


def _espiar_mkdtemp(monkeypatch, dirs_creados):
    """Envuelve tempfile.mkdtemp para registrar cada carpeta temporal creada
    (necesario porque dir_grupo es una variable local de _ejecutar_grupo, sin
    forma de leerla desde fuera cuando la funcion termina con una excepcion)."""
    mkdtemp_original = orquestador.tempfile.mkdtemp

    def _mkdtemp_espia(*args, **kwargs):
        ruta = mkdtemp_original(*args, **kwargs)
        dirs_creados.append(Path(ruta))
        return ruta

    monkeypatch.setattr(orquestador.tempfile, "mkdtemp", _mkdtemp_espia)


def test_ejecutar_grupo_limpia_directorio_temporal_si_falla_antes_de_invocar_darktable(
    tmp_path, monkeypatch
):
    """DEFECTO (AUDIT_12): si preparar una foto del grupo falla (aqui: el XMP
    de origen no existe) antes de llegar a invocar darktable-cli, dir_grupo no
    debe quedar huerfano en el temporal del sistema — antes de este fix, la
    limpieza vivia fuera de todo try/finally que cubriera ese tramo."""
    xmp_inexistente = tmp_path / "no_existe.xmp"
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy",
                xmp_raw=xmp_inexistente, xmp_jpg=xmp_inexistente)

    foto = tmp_path / "a.jpg"
    foto.write_bytes(b"origen")
    grupo = [(foto, tmp_path / "a_out.jpg", look)]

    dirs_creados: list[Path] = []
    _espiar_mkdtemp(monkeypatch, dirs_creados)

    with pytest.raises(FileNotFoundError):
        orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    dir_grupo = next(d for d in dirs_creados if "grupo" in d.name)
    assert not dir_grupo.exists(), "dir_grupo quedo huerfano tras la excepcion"


def test_ejecutar_grupo_limpia_directorio_temporal_si_falla_el_movido_final(tmp_path, monkeypatch):
    """DEFECTO (AUDIT_12): si mover el archivo producido al destino final falla
    (permisos, disco lleno...), dir_grupo tampoco debe quedar huerfano."""
    xmp = tmp_path / "look.xmp"
    xmp.write_bytes(b"xmp")
    look = Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)

    foto = tmp_path / "a.jpg"
    foto.write_bytes(b"origen")
    grupo = [(foto, tmp_path / "a_out.jpg", look)]

    dirs_creados: list[Path] = []
    _espiar_mkdtemp(monkeypatch, dirs_creados)
    monkeypatch.setattr(orquestador.subprocess, "run", _stub_subprocess_carpeta_ok())
    monkeypatch.setattr(
        orquestador.shutil, "move",
        lambda *a, **k: (_ for _ in ()).throw(OSError("permiso denegado simulado")),
    )

    with pytest.raises(OSError):
        orquestador._ejecutar_grupo(grupo, SOCIAL, Path("/usr/bin/darktable-cli"), 2)

    dir_grupo = next(d for d in dirs_creados if "grupo" in d.name)
    assert not dir_grupo.exists(), "dir_grupo quedo huerfano tras fallar el movido final"

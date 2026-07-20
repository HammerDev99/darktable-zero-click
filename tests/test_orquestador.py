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
    dimensiones_jpg,
    ejecutar_lote,
    look_escena,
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


def test_ejecutar_lote_invoca_al_completar_por_cada_trabajo(tmp_path, monkeypatch):
    """La UI necesita progreso incremental, no solo el resumen final por stdout."""
    def _procesar_falso(entrada, salida, look, hilos_omp, tamano, darktable_cli):
        return entrada, entrada.name != "falla.jpg", "detalle"

    monkeypatch.setattr(orquestador, "procesar_imagen", _procesar_falso)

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
    def _procesar_falso(entrada, salida, look, hilos_omp, tamano, darktable_cli):
        return entrada, True, "detalle"

    monkeypatch.setattr(orquestador, "procesar_imagen", _procesar_falso)

    look = look_escena("natural")
    trabajos = [(tmp_path / "a.jpg", tmp_path / "a_out.jpg", look)]

    ok, errores = ejecutar_lote(trabajos, SOCIAL, Path("/usr/bin/darktable-cli"))

    assert (ok, errores) == (1, 0)


def test_ejecutar_lote_registra_en_el_logger(tmp_path, monkeypatch, caplog):
    """SPEC-S08-G01: el registro de fondo no depende de que alguien haya
    visto stdout en el momento — debe quedar en el logger 'zeroclick'."""
    def _procesar_falso(entrada, salida, look, hilos_omp, tamano, darktable_cli):
        return entrada, entrada.name != "falla.jpg", "detalle"

    monkeypatch.setattr(orquestador, "procesar_imagen", _procesar_falso)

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

"""Tests para el motor de previsualización (Fase B)."""

import os
from pathlib import Path

from zeroclick.motor_previews import (
    ColaPreviews,
    clave_cache,
    generar_preview,
    obtener_preview_cacheado,
)
from zeroclick.orquestador import Look
from zeroclick.resultado import Failure, Success


def _mock_look(tmp_path: Path) -> Look:
    xmp = tmp_path / "dummy.xmp"
    xmp.write_text("xmp_content")
    return Look(tipo="escena", slug="dummy", etiqueta="Dummy", xmp_raw=xmp, xmp_jpg=xmp)


def test_clave_cache_cambia_con_mtime(tmp_path: Path):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)

    clave1 = clave_cache(foto, look)
    
    # Simular cambio en el archivo
    os.utime(foto, (foto.stat().st_atime, foto.stat().st_mtime + 10))
    clave2 = clave_cache(foto, look)
    
    assert clave1 != clave2


def test_obtener_preview_cacheado_retorna_none_si_no_existe(tmp_path: Path):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()

    assert obtener_preview_cacheado(foto, look, dir_cache) is None


def test_obtener_preview_cacheado_retorna_ruta_si_existe(tmp_path: Path):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()

    clave = clave_cache(foto, look)
    preview = dir_cache / f"{clave}.jpg"
    preview.write_text("preview_data")

    resultado = obtener_preview_cacheado(foto, look, dir_cache)
    assert resultado == preview


def test_generar_preview_exito(tmp_path: Path, monkeypatch):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()
    dt_cli = Path("/dummy/darktable-cli")

    def mock_procesar(*args, **kwargs):
        # args: entrada, salida, look, hilos_omp, tamano, darktable_cli
        salida = args[1]
        salida.write_text("preview_data")
        return (args[0], True, "ok")

    monkeypatch.setattr("zeroclick.motor_previews.procesar_imagen", mock_procesar)

    resultado = generar_preview(foto, look, dt_cli, dir_cache)
    assert isinstance(resultado, Success)
    assert resultado.valor.exists()
    assert resultado.valor.parent == dir_cache


def test_generar_preview_falla(tmp_path: Path, monkeypatch):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()
    dt_cli = Path("/dummy/darktable-cli")

    def mock_procesar(*args, **kwargs):
        return (args[0], False, "error de darktable")

    monkeypatch.setattr("zeroclick.motor_previews.procesar_imagen", mock_procesar)

    resultado = generar_preview(foto, look, dt_cli, dir_cache)
    assert isinstance(resultado, Failure)
    assert resultado.error == "error de darktable"


def test_cola_previews_encola_y_retorna_futuro(tmp_path: Path, monkeypatch):
    foto = tmp_path / "foto.jpg"
    foto.write_text("foto_data")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()
    dt_cli = Path("/dummy/darktable-cli")

    def mock_generar(*args, **kwargs):
        return Success(dir_cache / "mock.jpg")

    monkeypatch.setattr("zeroclick.motor_previews.generar_preview", mock_generar)

    cola = ColaPreviews(workers=1)
    futuro = cola.encolar(foto, look, dt_cli, dir_cache)
    
    resultado = futuro.result()
    assert isinstance(resultado, Success)
    cola.apagar()


def test_cola_previews_cancelar_pendientes(tmp_path: Path, monkeypatch):
    import time
    foto1 = tmp_path / "foto1.jpg"
    foto1.write_text("foto_data")
    foto2 = tmp_path / "foto2.jpg"
    foto2.write_text("foto_data2")
    look = _mock_look(tmp_path)
    dir_cache = tmp_path / "cache"
    dir_cache.mkdir()
    dt_cli = Path("/dummy/darktable-cli")

    def mock_generar(*args, **kwargs):
        time.sleep(0.5)
        return Success(dir_cache / "mock.jpg")

    monkeypatch.setattr("zeroclick.motor_previews.generar_preview", mock_generar)

    # Solo 1 worker, así el segundo trabajo queda pendiente
    cola = ColaPreviews(workers=1)
    f1 = cola.encolar(foto1, look, dt_cli, dir_cache)
    f2 = cola.encolar(foto2, look, dt_cli, dir_cache)

    cola.cancelar_pendientes()

    # f1 ya esta corriendo, f2 se cancela si no empezó
    assert f2.cancelled() or f1.done()
    
    cola.apagar()



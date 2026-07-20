"""Tests de deteccion de darktable-cli por plataforma (SPEC-S02-A2).

Aislados del entorno real via monkeypatch: pasan igual si la maquina que
corre los tests tiene darktable instalado o no, y sin depender de que la
CI eventualmente corra en Windows para probar esa rama (D5, Planning 02)."""

from pathlib import Path

from zeroclick.plataforma import detectar_darktable
from zeroclick.resultado import Failure, Success


def test_encuentra_ruta_conocida_de_la_plataforma(monkeypatch, tmp_path):
    ruta_falsa = tmp_path / "darktable-cli"
    ruta_falsa.touch()
    monkeypatch.setattr("zeroclick.plataforma.RUTAS_CONOCIDAS", {"Darwin": [ruta_falsa]})

    resultado = detectar_darktable(sistema="Darwin")

    assert isinstance(resultado, Success)
    assert resultado.valor == ruta_falsa


def test_recurre_a_path_si_no_hay_ruta_conocida(monkeypatch):
    monkeypatch.setattr("zeroclick.plataforma.RUTAS_CONOCIDAS", {})
    monkeypatch.setattr("shutil.which", lambda _: "/usr/local/bin/darktable-cli")

    resultado = detectar_darktable(sistema="Darwin")

    assert isinstance(resultado, Success)
    assert resultado.valor == Path("/usr/local/bin/darktable-cli")


def test_falla_con_mensaje_guiado_si_no_se_encuentra_en_ningun_lado(monkeypatch):
    monkeypatch.setattr("zeroclick.plataforma.RUTAS_CONOCIDAS", {})
    monkeypatch.setattr("shutil.which", lambda _: None)

    resultado = detectar_darktable(sistema="Windows")

    assert isinstance(resultado, Failure)
    assert "Windows" in resultado.error
    assert "darktable.org/install" in resultado.error


def test_plataforma_no_registrada_no_revienta_solo_falla():
    """Una plataforma sin entrada en RUTAS_CONOCIDAS (p. ej. Linux, aun sin
    Fase E) debe fallar con guia, no lanzar KeyError."""
    resultado = detectar_darktable(sistema="Linux")
    assert isinstance(resultado, Failure)

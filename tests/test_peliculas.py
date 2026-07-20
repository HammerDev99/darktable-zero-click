"""Tests de peliculas.py (SPEC-S02-A3).

Deliberadamente NO dependen de la coleccion RawTherapee real (403MB,
gitignored — no existe en un clon fresco del repo). La logica de resolucion
se prueba de forma pura, inyectando un catalogo sintetico via monkeypatch,
para que la suite sea portable a cualquier maquina."""

import pytest

from zeroclick import peliculas as p

CATALOGO_SINTETICO = {
    "Fuji Velvia 50": "Color/Fuji/Fuji Velvia 50.png",
    "Kodak Portra 400 UC 1 -": "Color/Kodak/Kodak Portra 400 UC 1 -.png",
    "Kodak Portra 400 UC 2": "Color/Kodak/Kodak Portra 400 UC 2.png",
    "Kodak Portra 400 UC 3 +": "Color/Kodak/Kodak Portra 400 UC 3 +.png",
    "TealOrange": "Creativo/TealOrange.png",
    "TealOrange1": "Creativo/TealOrange1.png",
    "ZeroClick Teal Orange": "Custom/ZeroClick Teal Orange.cube",
}


@pytest.fixture(autouse=True)
def catalogo_falso(monkeypatch):
    """Reemplaza listar_peliculas() por el catalogo sintetico en todos los
    tests de este archivo."""
    monkeypatch.setattr(p, "listar_peliculas", lambda: dict(CATALOGO_SINTETICO))


def test_normalizar_ignora_tildes_mayusculas_y_separadores():
    assert p._normalizar("Ektachromé-100_VS") == "ektachrome 100 vs"


def test_resolver_unico_por_coincidencia_difusa():
    (nombre, ruta), ambiguos = p.resolver_pelicula("velvia 50")
    assert nombre == "Fuji Velvia 50"
    assert ambiguos == []


def test_resolver_exacto_gana_sobre_ambiguo():
    """'ZeroClick Teal Orange' contiene las palabras de 'TealOrange' por
    substring, pero al escribir el nombre completo exacto debe ganar sobre
    los demas candidatos difusos."""
    (nombre, _), ambiguos = p.resolver_pelicula("ZeroClick Teal Orange")
    assert nombre == "ZeroClick Teal Orange"
    assert ambiguos == []


def test_resolver_ambiguo_sin_exacto_ni_neutro_unico():
    resultado, ambiguos = p.resolver_pelicula("teal orange")
    assert resultado is None
    assert set(ambiguos) == {"TealOrange", "TealOrange1", "ZeroClick Teal Orange"}


def test_resolver_prefiere_variante_neutra_sin_sufijo_push_pull():
    (nombre, _), ambiguos = p.resolver_pelicula("portra 400 uc")
    assert nombre == "Kodak Portra 400 UC 2"
    assert ambiguos == []


def test_resolver_no_encontrado():
    resultado, ambiguos = p.resolver_pelicula("pelicula-inexistente-xyz")
    assert resultado is None
    assert ambiguos == []


def test_lut3d_v3_tamano_struct_exacto():
    """Struct de 12940 bytes: filepath[512] + 3 ints + c_clut[12288] + lutname[128]."""
    assert len(p.lut3d_v3("Color/Fuji/Fuji Velvia 50.png")) == 12940


def test_lut3d_v3_rechaza_ruta_demasiado_larga():
    with pytest.raises(AssertionError):
        p.lut3d_v3("x" * 512)

"""Tests de contrato para presets.py (SPEC-S02-A3).

Formalizan los `assert len(p)==N` que antes vivian sueltos dentro de cada
constructor: si un struct de darktable cambia de version y el tamano deja de
calzar, esto falla en CI, no en silencio dentro de darktable (el bug del
AUDIT_01)."""

import dataclasses
import hashlib

import pytest

from zeroclick import presets as p


@pytest.mark.parametrize(
    "nombre, llamada, tamano_esperado",
    [
        ("sigmoid_v3", lambda: p.sigmoid_v3(), 56),
        ("colorbalancergb_v5", lambda: p.colorbalancergb_v5(), 132),
        ("diffuse_v2 fast", lambda: p.diffuse_v2("fast"), 60),
        ("diffuse_v2 normal", lambda: p.diffuse_v2("normal"), 60),
        ("denoiseprofile_v12_auto", lambda: p.denoiseprofile_v12_auto(), 416),
        ("toneequal_v2 soft", lambda: p.toneequal_v2("soft", 0.25), 72),
        ("toneequal_v2 medium", lambda: p.toneequal_v2("medium", 0.45), 72),
        ("toneequal_v2 strong", lambda: p.toneequal_v2("strong", 0.65), 72),
        ("hazeremoval_v3", lambda: p.hazeremoval_v3(), 16),
        ("velvia_v2", lambda: p.velvia_v2(), 8),
    ],
)
def test_tamano_struct_exacto(nombre, llamada, tamano_esperado):
    """Cada constructor debe producir exactamente el tamano del struct C
    verificado contra darktable release-5.6.0 (Regla Critica #1, CLAUDE.md)."""
    assert len(llamada()) == tamano_esperado, (
        f"{nombre}: tamano incorrecto — revisar contra el struct C de darktable 5.6"
    )


def test_presets_tiene_ocho_escenas():
    assert len(p.PRESETS) == 8


def test_cada_escena_es_instancia_de_escena_tipada():
    for nombre, escena in p.PRESETS.items():
        assert isinstance(escena, p.Escena), f"{nombre} no es una Escena"
        assert escena.desc, f"{nombre} sin descripcion"


def test_escena_es_inmutable():
    escena = next(iter(p.PRESETS.values()))
    with pytest.raises(dataclasses.FrozenInstanceError):
        escena.desc = "mutado"  # type: ignore[misc]


def test_xmp_de_escenas_es_reproducible_byte_a_byte():
    """Regresion critica: el conjunto de los 16 XMP de escena debe producir
    siempre el mismo hash. Este valor se valido cruzado contra el hash de
    referencia de AUDIT_03 (`shasum -a 256 presets/*.xmp | shasum -a 256` =
    eb0dc62f...) sobre el mismo contenido — difieren en el numero porque el
    formato de hashing es distinto (shasum incluye nombres de archivo), pero
    ambos parten de los mismos 16 XMP verificados sin cambios. Si este test
    falla, algo cambio el comportamiento observable de una escena sin querer."""
    HASH_CONOCIDO = "a0b9ab395358d0c14008f76a93eec05f86c51389a39bece2bc2ec40659c8e411"

    hasher_conjunto = hashlib.sha256()
    for nombre in sorted(p.PRESETS):
        escena = p.PRESETS[nombre]
        raw_items, jpg_items = p.ensamblar_escena(escena)
        for items in (raw_items, jpg_items):
            xmp = p.build_xmp(items).encode("utf-8")
            hasher_conjunto.update(hashlib.sha256(xmp).hexdigest().encode())

    assert hasher_conjunto.hexdigest() == HASH_CONOCIDO

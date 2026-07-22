"""Guardas estructurales del proyecto — invariantes de arquitectura que se
verifican escaneando el código fuente, no ejecutándolo."""

from pathlib import Path

RAIZ_SRC = Path(__file__).resolve().parent.parent / "src"


def test_ningun_modulo_fuera_de_visor_toca_la_superficie_de_imagen():
    """SPEC-S10-I03: la superficie de imagen (_LabelEscalable, expuesta como
    lbl_original/lbl_imagen) es un detalle interno de VisorComparativo — el
    contrato público estable es cargar_preview() (ver docstring de la
    clase). Congelado con este test para que la Fase J (visor con zoom/pan,
    DIF-05-01) pueda cambiar la superficie a QGraphicsView sin que ningún
    llamador externo se haya acoplado a lbl_original/lbl_imagen mientras
    tanto."""
    archivo_visor = RAIZ_SRC / "view" / "visor.py"
    ofensores = []
    for archivo in RAIZ_SRC.rglob("*.py"):
        if archivo == archivo_visor:
            continue
        contenido = archivo.read_text(encoding="utf-8")
        if "lbl_original" in contenido or "lbl_imagen" in contenido:
            ofensores.append(str(archivo.relative_to(RAIZ_SRC)))

    assert not ofensores, (
        f"Tocan la superficie interna del visor (deberían usar cargar_preview "
        f"en su lugar): {ofensores}"
    )

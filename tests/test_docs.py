from pathlib import Path


def test_mkdocs_estructura_basica():
    """Verifica que la estructura base de MkDocs se haya inicializado correctamente."""
    root_dir = Path(__file__).parent.parent
    mkdocs_yml_path = root_dir / "mkdocs.yml"
    docs_source_dir = root_dir / "docs" / "source"
    index_md_path = docs_source_dir / "index.md"

    # 1. Verificar existencia de archivos
    assert mkdocs_yml_path.exists(), "mkdocs.yml no existe en la raiz"
    assert docs_source_dir.exists() and docs_source_dir.is_dir(), "docs/source/ no es un directorio"
    assert index_md_path.exists(), "docs/source/index.md no existe"

    # 2. Verificar que mkdocs.yml apunta a docs/source
    with open(mkdocs_yml_path, encoding="utf-8") as f:
        mkdocs_content = f.read()
    
    docs_dir_valid = (
        "docs_dir: docs/source" in mkdocs_content or 
        "docs_dir: 'docs/source'" in mkdocs_content or 
        'docs_dir: "docs/source"' in mkdocs_content
    )
    assert docs_dir_valid, "mkdocs.yml no tiene docs_dir configurado a docs/source"

    # 3. Verificar que pyproject.toml tiene las dependencias correctas
    pyproject_path = root_dir / "pyproject.toml"
    with open(pyproject_path, encoding="utf-8") as f:
        content = f.read()
    
    assert "mkdocs" in content, "mkdocs no fue agregado a pyproject.toml"
    assert "mkdocs-material" in content, "mkdocs-material no fue agregado a pyproject.toml"

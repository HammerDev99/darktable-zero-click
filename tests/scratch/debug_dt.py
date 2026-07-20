import sys
from pathlib import Path

# Ajusta el path para importar (src/ tras la migracion a MVC del Sprint 06;
# reubicado a tests/scratch/ despues, un nivel mas profundo)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from model.orquestador import DIR_ENTRADA, Tamano, look_pelicula, procesar_imagen
from utils.plataforma import detectar_darktable


def main():
    dir_script = Path(__file__).resolve().parent

    dt_res = detectar_darktable()
    if not dt_res.is_ok():
        print("No se encontro darktable-cli.")
        return
    dt_cli = dt_res.valor

    # Buscar una imagen de prueba
    if not DIR_ENTRADA.exists() or not list(DIR_ENTRADA.glob("*.*")):
        print(f"No hay imagenes en {DIR_ENTRADA}. Ajusta la ruta en el script.")
        return

    img_prueba = list(DIR_ENTRADA.glob("*.*"))[0]

    # Crear look natural
    from model.orquestador import look_escena
    look_nat = look_escena("natural")
    salida_nat = dir_script / "test_output_nat.jpg"
    if salida_nat.exists():
        salida_nat.unlink()

    procesar_imagen(img_prueba, salida_nat, look_nat, 2, Tamano(800, 800, 80), dt_cli)

    # Crear un look de pelicula
    look = look_pelicula("Kodak Ektar 100", "kodak-ektar-100.png")
    salida = dir_script / "test_output.jpg"
    if salida.exists():
        salida.unlink()

    procesar_imagen(img_prueba, salida, look, 2, Tamano(800, 800, 80), dt_cli)
    
    import hashlib
    hash_nat = (hashlib.md5(salida_nat.read_bytes()).hexdigest()
                if salida_nat.exists() else "NO GENERADO")
    hash_pel = (hashlib.md5(salida.read_bytes()).hexdigest()
                if salida.exists() else "NO GENERADO")
    
    print(f"Hash Natural: {hash_nat}")
    print(f"Hash Pelicula: {hash_pel}")
    if hash_nat == hash_pel:
        print("ERROR: ¡La imagen es exactamente igual! "
              "El XMP de pelicula no está aplicando cambios.")
    else:
        print("EXITO: Las imagenes son diferentes, la pelicula si altera los pixeles.")

if __name__ == "__main__":
    main()

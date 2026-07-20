"""Punto de entrada principal para empaquetado (SPEC-S05-D1, migrado a src/ MVC).

El repo de referencia (GestionExpedienteElectronico_Version1) rama entre
`from src.view import X` (frozen) y `from view import X` (dev) porque en su
toolchain PyInstaller resuelve los paquetes bajo un prefijo distinto al de
desarrollo. Verificado empiricamente en este proyecto: PyInstaller empaqueta
model/view/controller/utils como paquetes planos alcanzables SIN el prefijo
`src.` en ambos modos (el intento con la rama fallaba en frozen con
`ModuleNotFoundError: No module named 'src.view'`), asi que un unico import
sin rama resuelve correctamente en dev y en frozen."""

from view.main import iniciar_app

if __name__ == "__main__":
    iniciar_app()

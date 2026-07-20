"""Motor de previsualización (Fase B).

Provee previews a baja resolución con caché en disco y cola de prioridades.
"""

import hashlib
import os
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

from zeroclick.orquestador import Look, Tamano, procesar_imagen
from zeroclick.resultado import Failure, Result, Success

# Bounds sugeridos para preview (rápido de renderizar, suficiente para UI)
PREVIEW_TAMANO = Tamano(ancho=720, alto=720, calidad=80)


def clave_cache(entrada: Path, look: Look) -> str:
    """Calcula un hash único para la combinación de foto y look."""
    # Usamos path absoluto, mtime de la foto, el slug del look y el mtime de su XMP
    xmp = look.xmp_para(entrada)
    # Si el XMP no existe aun (ej. mock en tests sin archivo real), usamos 0
    xmp_mtime = xmp.stat().st_mtime if xmp.exists() else 0.0
    
    estado = (
        str(entrada.absolute()),
        entrada.stat().st_mtime,
        look.slug,
        xmp_mtime
    )
    return hashlib.md5(str(estado).encode("utf-8")).hexdigest()


def obtener_preview_cacheado(entrada: Path, look: Look, dir_cache: Path) -> Path | None:
    """Retorna la ruta al preview cacheado si existe y es válido, o None."""
    clave = clave_cache(entrada, look)
    preview = dir_cache / f"{clave}.jpg"
    if preview.exists():
        return preview
    return None


def generar_preview(
    entrada: Path, look: Look, darktable_cli: Path, dir_cache: Path
) -> Result[Path, str]:
    """Genera un preview a baja resolución usando procesar_imagen y lo cachea.
    Si ya existe un cache válido, retorna su ruta sin procesar."""
    # 1. Chequeo de cache
    cacheado = obtener_preview_cacheado(entrada, look, dir_cache)
    if cacheado:
        return Success(cacheado)
        
    # 2. Generación
    dir_cache.mkdir(parents=True, exist_ok=True)
    clave = clave_cache(entrada, look)
    salida = dir_cache / f"{clave}.jpg"
    
    hilos_omp = max(1, (os.cpu_count() or 4) // 3)  # Usar heurística similar a orquestador
    
    _, exito, mensaje = procesar_imagen(
        entrada, salida, look, hilos_omp, PREVIEW_TAMANO, darktable_cli
    )
    
    if exito:
        return Success(salida)
    return Failure(mensaje)


class ColaPreviews:
    """Cola de trabajos de preview cancelable con prioridad."""
    
    def __init__(self, workers: int = 2):
        self.executor = ThreadPoolExecutor(max_workers=workers)
        self.futuros: dict[str, Future] = {}
        
    def encolar(self, entrada: Path, look: Look, darktable_cli: Path, dir_cache: Path) -> Future:
        """Encola la generación de un preview."""
        clave = clave_cache(entrada, look)
        if clave in self.futuros and not self.futuros[clave].done():
            return self.futuros[clave]
            
        def tarea():
            return generar_preview(entrada, look, darktable_cli, dir_cache)
            
        futuro = self.executor.submit(tarea)
        self.futuros[clave] = futuro
        return futuro

    def cancelar_pendientes(self):
        """Cancela los trabajos que aún no han empezado."""
        for futuro in self.futuros.values():
            futuro.cancel()
        # Limpiamos referencias a futuros terminados o cancelados
        self.futuros = {k: f for k, f in self.futuros.items() if not (f.done() or f.cancelled())}

    def apagar(self):
        self.executor.shutdown(wait=False, cancel_futures=True)

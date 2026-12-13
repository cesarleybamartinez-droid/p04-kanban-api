"""
src/api/dependencies.py
Proveedores de dependencias inyectables para los endpoints de FastAPI.
"""

from collections.abc import Generator
from pathlib import Path

from src.persistence.database import obtener_conexion
from src.persistence.repository import RepositorioTareas
from src.services.kanban_service import KanbanService

RUTA_BD_POR_DEFECTO = Path("data") / "kanban.db"


def obtener_servicio() -> Generator[KanbanService, None, None]:
    """Abre una conexión por petición, entrega KanbanService y cierra al finalizar."""
    conexion = obtener_conexion(str(RUTA_BD_POR_DEFECTO))
    try:
        repositorio = RepositorioTareas(conexion)
        yield KanbanService(repositorio)
    finally:
        conexion.close()
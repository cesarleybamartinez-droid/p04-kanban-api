""" Modulo de persistencia relacional con SQLite. """

from src.persistence.database import obtener_conexion, inicializar_base_de_datos
from src.persistence.repository import RepositorioTareas

__all__ = [
    "obtener_conexion",
    "inicializar_base_de_datos",
    "RepositorioTareas",
]
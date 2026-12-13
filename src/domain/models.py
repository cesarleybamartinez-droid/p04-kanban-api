"""
src/domain/models.py
Entidades y Enumeraciones del Tablero Kanban.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Optional

from src.domain.exceptions import TareaInvalidaError, TransicionInvalidaError


class EstadoTarea(StrEnum):
    """Columnas de flujo de trabajo en el tablero Kanban."""
    TODO = "TODO"
    IN_PROGRESS = "IN_PROGRESS"
    REVIEW = "REVIEW"
    DONE = "DONE"
    ARCHIVED = "ARCHIVED"


class PrioridadTarea(StrEnum):
    """Niveles de criticidad de las tareas."""
    BAJA = "BAJA"
    MEDIA = "MEDIA"
    ALTA = "ALTA"
    URGENTE = "URGENTE"


# Matriz de transiciones permitidas (Máquina de estados finitos)
TRANSICIONES_PERMITIDAS: dict[EstadoTarea, set[EstadoTarea]] = {
    EstadoTarea.TODO: {EstadoTarea.IN_PROGRESS, EstadoTarea.ARCHIVED},
    EstadoTarea.IN_PROGRESS: {EstadoTarea.REVIEW, EstadoTarea.TODO, EstadoTarea.ARCHIVED},
    EstadoTarea.REVIEW: {EstadoTarea.DONE, EstadoTarea.IN_PROGRESS, EstadoTarea.ARCHIVED},
    EstadoTarea.DONE: {EstadoTarea.ARCHIVED, EstadoTarea.IN_PROGRESS},
    EstadoTarea.ARCHIVED: {EstadoTarea.TODO},  # Reactivación
}


@dataclass
class Tarea:
    """Entidad principal que representa un ítem o tarjeta en el tablero."""
    titulo: str
    id: Optional[int] = None
    descripcion: str = ""
    estado: EstadoTarea = EstadoTarea.TODO
    prioridad: PrioridadTarea = PrioridadTarea.MEDIA
    fecha_creacion: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None
    fecha_limite: Optional[datetime] = None

    def __post_init__(self) -> None:
        self.titulo = self.titulo.strip()
        if not self.titulo:
            raise TareaInvalidaError("El título de la tarea no puede estar vacío.")

        ahora = datetime.now()
        if self.fecha_creacion is None:
            self.fecha_creacion = ahora
        if self.fecha_actualizacion is None:
            self.fecha_actualizacion = ahora

    def mover_a(self, nuevo_estado: EstadoTarea) -> None:
        """
        Cambia el estado de la tarea validando la máquina de estados.
        Lanza TransicionInvalidaError si el cambio no está permitido.
        """
        if nuevo_estado == self.estado:
            return  # No hay cambio, operación idempotente

        permitidos = TRANSICIONES_PERMITIDAS.get(self.estado, set())
        if nuevo_estado not in permitidos:
            raise TransicionInvalidaError(
                f"Transición inválida: No se puede mover una tarea de "
                f"'{self.estado}' a '{nuevo_estado}'."
            )

        self.estado = nuevo_estado
        self.fecha_actualizacion = datetime.now()

    def actualizar_datos(
        self,
        titulo: Optional[str] = None,
        descripcion: Optional[str] = None,
        prioridad: Optional[PrioridadTarea] = None,
        fecha_limite: Optional[datetime] = None,
    ) -> None:
        """Actualiza atributos mutables de la tarea."""
        hubo_cambio = False
        if titulo is not None:
            titulo_limpio = titulo.strip()
            if not titulo_limpio:
                raise TareaInvalidaError("El nuevo título no puede estar vacío.")
            self.titulo = titulo_limpio
            hubo_cambio = True

        if descripcion is not None:
            self.descripcion = descripcion.strip()
            hubo_cambio = True

        if prioridad is not None:
            self.prioridad = prioridad
            hubo_cambio = True

        if fecha_limite is not None:
            self.fecha_limite = fecha_limite
            hubo_cambio = True

        if hubo_cambio:
            self.fecha_actualizacion = datetime.now()

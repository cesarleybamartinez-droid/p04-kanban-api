"""
src/schemas/tarea.py
Esquemas Pydantic v2 (DTOs) para validación de entrada y serialización de salida HTTP.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.domain.models import EstadoTarea, PrioridadTarea


class TareaCreate(BaseModel):
    """Contrato de entrada para crear una nueva tarea (POST)."""

    titulo: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Título breve y claro de la tarea",
        examples=["Implementar autenticación JWT"],
    )
    descripcion: str = Field(
        default="",
        max_length=1000,
        description="Detalles o criterios de aceptación de la tarea",
        examples=["Configurar tokens de acceso y refresco con expiración"],
    )
    prioridad: PrioridadTarea = Field(
        default=PrioridadTarea.MEDIA,
        description="Nivel de prioridad inicial",
    )
    fecha_limite: Optional[datetime] = Field(
        default=None,
        description="Fecha y hora límite opcional en formato ISO 8601",
    )

    @field_validator("titulo")
    @classmethod
    def validar_titulo_no_vacio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El título no puede contener solo espacios en blanco.")
        return limpio

    @field_validator("descripcion")
    @classmethod
    def limpiar_descripcion(cls, valor: str) -> str:
        return valor.strip()


class TareaUpdate(BaseModel):
    """Contrato de entrada para actualización parcial de datos (PATCH)."""

    titulo: Optional[str] = Field(default=None, min_length=1, max_length=120)
    descripcion: Optional[str] = Field(default=None, max_length=1000)
    prioridad: Optional[PrioridadTarea] = None
    fecha_limite: Optional[datetime] = None

    @field_validator("titulo")
    @classmethod
    def validar_titulo_si_existe(cls, valor: Optional[str]) -> Optional[str]:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El título no puede contener solo espacios en blanco.")
        return limpio

    @field_validator("descripcion")
    @classmethod
    def limpiar_descripcion_si_existe(cls, valor: Optional[str]) -> Optional[str]:
        return valor.strip() if valor is not None else None


class TareaEstadoUpdate(BaseModel):
    """Contrato específico para mover una tarjeta entre columnas del tablero."""

    nuevo_estado: EstadoTarea = Field(
        ...,
        description="Columna destino a la que se desea mover la tarea",
    )


class TareaResponse(BaseModel):
    """Contrato de salida JSON que expone una tarea al cliente."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descripcion: str
    estado: EstadoTarea
    prioridad: PrioridadTarea
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    fecha_limite: Optional[datetime] = None


class TableroResumenResponse(BaseModel):
    """Resumen cuantitativo de tarjetas por columna del tablero Kanban."""

    total: int
    por_estado: dict[EstadoTarea, int]
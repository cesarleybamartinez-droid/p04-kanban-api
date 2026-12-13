"""
src/api/v1/endpoints/tareas.py
Rutas RESTful para la gestión de tareas del Tablero Kanban.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from src.api.dependencies import obtener_servicio
from src.domain.models import EstadoTarea, PrioridadTarea
from src.schemas.tarea import (
    TableroResumenResponse,
    TareaCreate,
    TareaEstadoUpdate,
    TareaResponse,
    TareaUpdate,
)
from src.services.kanban_service import KanbanService

router = APIRouter(prefix="/tareas", tags=["Tareas"])


@router.post(
    "",
    response_model=TareaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva tarea",
)
def crear_tarea(
    datos: TareaCreate,
    servicio: KanbanService = Depends(obtener_servicio),
) -> TareaResponse:
    tarea = servicio.crear_tarea(datos)
    return TareaResponse.model_validate(tarea)


@router.get(
    "",
    response_model=list[TareaResponse],
    summary="Listar tareas con filtros y paginación",
)
def listar_tareas(
    estado: Optional[EstadoTarea] = Query(default=None, description="Filtrar por columna"),
    prioridad: Optional[PrioridadTarea] = Query(default=None, description="Filtrar por prioridad"),
    limite: int = Query(default=50, ge=1, le=200, description="Máximo de resultados"),
    offset: int = Query(default=0, ge=0, description="Desplazamiento para paginación"),
    servicio: KanbanService = Depends(obtener_servicio),
) -> list[TareaResponse]:
    tareas = servicio.listar_tareas(
        estado=estado,
        prioridad=prioridad,
        limite=limite,
        offset=offset,
    )
    return [TareaResponse.model_validate(t) for t in tareas]


@router.get(
    "/resumen",
    response_model=TableroResumenResponse,
    summary="Obtener resumen cuantitativo del tablero por columna",
)
def obtener_resumen(
    servicio: KanbanService = Depends(obtener_servicio),
) -> TableroResumenResponse:
    return servicio.obtener_resumen_tablero()


@router.get(
    "/{tarea_id}",
    response_model=TareaResponse,
    summary="Obtener detalle de una tarea por ID",
)
def obtener_tarea(
    tarea_id: int,
    servicio: KanbanService = Depends(obtener_servicio),
) -> TareaResponse:
    tarea = servicio.obtener_tarea(tarea_id)
    return TareaResponse.model_validate(tarea)


@router.patch(
    "/{tarea_id}",
    response_model=TareaResponse,
    summary="Actualizar parcialmente los datos de una tarea",
)
def actualizar_tarea(
    tarea_id: int,
    datos: TareaUpdate,
    servicio: KanbanService = Depends(obtener_servicio),
) -> TareaResponse:
    tarea = servicio.actualizar_tarea(tarea_id, datos)
    return TareaResponse.model_validate(tarea)


@router.patch(
    "/{tarea_id}/estado",
    response_model=TareaResponse,
    summary="Mover una tarea a otra columna del tablero",
)
def mover_tarea(
    tarea_id: int,
    datos: TareaEstadoUpdate,
    servicio: KanbanService = Depends(obtener_servicio),
) -> TareaResponse:
    tarea = servicio.mover_tarea(tarea_id, datos.nuevo_estado)
    return TareaResponse.model_validate(tarea)


@router.delete(
    "/{tarea_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar definitivamente una tarea",
)
def eliminar_tarea(
    tarea_id: int,
    servicio: KanbanService = Depends(obtener_servicio),
) -> Response:
    servicio.eliminar_tarea(tarea_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
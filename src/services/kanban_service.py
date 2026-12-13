"""
src/services/kanban_service.py
Capa de Servicios: Orquesta los casos de uso del tablero Kanban.
"""

from typing import Optional

from src.domain.exceptions import TareaNoEncontradaError
from src.domain.models import EstadoTarea, PrioridadTarea, Tarea
from src.persistence.repository import RepositorioTareas
from src.schemas.tarea import TableroResumenResponse, TareaCreate, TareaUpdate


class KanbanService:
    """Servicio de aplicación para gestionar tareas y flujos del tablero Kanban."""

    def __init__(self, repositorio: RepositorioTareas) -> None:
        self._repositorio = repositorio

    def crear_tarea(self, datos: TareaCreate) -> Tarea:
        """Crea una nueva tarea en estado inicial TODO y la persiste."""
        tarea = Tarea(
            titulo=datos.titulo,
            descripcion=datos.descripcion,
            prioridad=datos.prioridad,
            fecha_limite=datos.fecha_limite,
        )
        return self._repositorio.crear(tarea)

    def obtener_tarea(self, tarea_id: int) -> Tarea:
        """Retorna una tarea por su ID o lanza TareaNoEncontradaError."""
        tarea = self._repositorio.obtener_por_id(tarea_id)
        if tarea is None:
            raise TareaNoEncontradaError(
                f"No existe ninguna tarea con el ID #{tarea_id}."
            )
        return tarea

    def listar_tareas(
        self,
        estado: Optional[EstadoTarea] = None,
        prioridad: Optional[PrioridadTarea] = None,
        limite: int = 50,
        offset: int = 0,
    ) -> list[Tarea]:
        """Lista tareas con filtros opcionales por columna, prioridad y paginación."""
        return self._repositorio.listar(
            estado=estado,
            prioridad=prioridad,
            limite=limite,
            offset=offset,
        )

    def actualizar_tarea(self, tarea_id: int, datos: TareaUpdate) -> Tarea:
        """Actualiza parcialmente los campos editables de una tarea existente."""
        tarea = self.obtener_tarea(tarea_id)
        tarea.actualizar_datos(
            titulo=datos.titulo,
            descripcion=datos.descripcion,
            prioridad=datos.prioridad,
            fecha_limite=datos.fecha_limite,
        )
        return self._repositorio.actualizar(tarea)

    def mover_tarea(self, tarea_id: int, nuevo_estado: EstadoTarea) -> Tarea:
        """
        Mueve una tarea a otra columna validando la máquina de estados.
        Solo persiste si la transición es permitida por el dominio.
        """
        tarea = self.obtener_tarea(tarea_id)
        tarea.mover_a(nuevo_estado)
        return self._repositorio.actualizar(tarea)

    def eliminar_tarea(self, tarea_id: int) -> None:
        """Elimina una tarea por ID o lanza TareaNoEncontradaError si no existe."""
        eliminada = self._repositorio.eliminar(tarea_id)
        if not eliminada:
            raise TareaNoEncontradaError(
                f"No existe ninguna tarea con el ID #{tarea_id}."
            )

    def obtener_resumen_tablero(self) -> TableroResumenResponse:
        """Retorna el conteo total de tareas y su distribución por columna."""
        por_estado = self._repositorio.contar_por_estado()
        return TableroResumenResponse(
            total=sum(por_estado.values()),
            por_estado=por_estado,
        )
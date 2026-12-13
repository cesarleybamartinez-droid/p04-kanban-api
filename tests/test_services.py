"""
tests/test_services.py
Pruebas de integración de KanbanService usando SQLite en memoria.
"""

import pytest

from src.domain.exceptions import TareaNoEncontradaError, TransicionInvalidaError
from src.domain.models import EstadoTarea, PrioridadTarea
from src.persistence.database import inicializar_base_de_datos, obtener_conexion
from src.persistence.repository import RepositorioTareas
from src.schemas.tarea import TareaCreate, TareaUpdate
from src.services.kanban_service import KanbanService


@pytest.fixture
def servicio():
    """Provee un KanbanService conectado a una base de datos aislada en memoria."""
    conexion = obtener_conexion(":memory:")
    inicializar_base_de_datos(conexion)
    repo = RepositorioTareas(conexion)
    yield KanbanService(repo)
    conexion.close()


def test_crear_y_obtener_tarea(servicio: KanbanService):
    """Debe crear una tarea válida y recuperarla por su ID."""
    creada = servicio.crear_tarea(
        TareaCreate(
            titulo="Diseñar endpoints",
            descripcion="Definir rutas REST v1",
            prioridad=PrioridadTarea.ALTA,
        )
    )

    assert creada.id is not None
    obtenida = servicio.obtener_tarea(creada.id)
    assert obtenida.titulo == "Diseñar endpoints"
    assert obtenida.estado == EstadoTarea.TODO
    assert obtenida.prioridad == PrioridadTarea.ALTA


def test_obtener_tarea_inexistente_lanza_error(servicio: KanbanService):
    """Buscar un ID inexistente debe lanzar TareaNoEncontradaError."""
    with pytest.raises(TareaNoEncontradaError, match="ID #999"):
        servicio.obtener_tarea(999)


def test_actualizar_tarea_parcialmente(servicio: KanbanService):
    """Debe modificar solo los campos enviados manteniendo los demás intactos."""
    creada = servicio.crear_tarea(
        TareaCreate(titulo="Título inicial", descripcion="Detalle original")
    )

    actualizada = servicio.actualizar_tarea(
        creada.id,
        TareaUpdate(prioridad=PrioridadTarea.URGENTE),
    )

    assert actualizada.titulo == "Título inicial"
    assert actualizada.descripcion == "Detalle original"
    assert actualizada.prioridad == PrioridadTarea.URGENTE


def test_mover_tarea_flujo_completo_y_bloqueo_ilegal(servicio: KanbanService):
    """Debe permitir el flujo legal y bloquear saltos inválidos sin alterar la BD."""
    tarea = servicio.crear_tarea(TareaCreate(titulo="Implementar FastAPI"))

    # Intento ilegal: TODO -> DONE directo
    with pytest.raises(TransicionInvalidaError):
        servicio.mover_tarea(tarea.id, EstadoTarea.DONE)

    # Confirmar que el estado en BD no se corrompió
    assert servicio.obtener_tarea(tarea.id).estado == EstadoTarea.TODO

    # Flujo válido completo: TODO -> IN_PROGRESS -> REVIEW -> DONE
    servicio.mover_tarea(tarea.id, EstadoTarea.IN_PROGRESS)
    servicio.mover_tarea(tarea.id, EstadoTarea.REVIEW)
    final = servicio.mover_tarea(tarea.id, EstadoTarea.DONE)

    assert final.estado == EstadoTarea.DONE


def test_eliminar_tarea_y_error_si_no_existe(servicio: KanbanService):
    """Debe eliminar una tarea existente y fallar al intentar borrarla de nuevo."""
    tarea = servicio.crear_tarea(TareaCreate(titulo="Tarea descartable"))

    servicio.eliminar_tarea(tarea.id)

    with pytest.raises(TareaNoEncontradaError):
        servicio.eliminar_tarea(tarea.id)


def test_obtener_resumen_tablero(servicio: KanbanService):
    """Debe calcular el total global y el conteo exacto por columna."""
    t1 = servicio.crear_tarea(TareaCreate(titulo="T1"))
    t2 = servicio.crear_tarea(TareaCreate(titulo="T2"))
    servicio.crear_tarea(TareaCreate(titulo="T3"))

    servicio.mover_tarea(t1.id, EstadoTarea.IN_PROGRESS)
    servicio.mover_tarea(t2.id, EstadoTarea.ARCHIVED)

    resumen = servicio.obtener_resumen_tablero()

    assert resumen.total == 3
    assert resumen.por_estado[EstadoTarea.TODO] == 1
    assert resumen.por_estado[EstadoTarea.IN_PROGRESS] == 1
    assert resumen.por_estado[EstadoTarea.ARCHIVED] == 1
    assert resumen.por_estado[EstadoTarea.DONE] == 0
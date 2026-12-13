"""
tests/test_repository.py
Pruebas de integración del RepositorioTareas contra SQLite en memoria.
"""

from datetime import datetime
import pytest

from src.domain.models import EstadoTarea, PrioridadTarea, Tarea
from src.persistence.database import inicializar_base_de_datos, obtener_conexion
from src.persistence.repository import RepositorioTareas


@pytest.fixture
def repositorio():
    """Provee un repositorio aislado en memoria para cada prueba."""
    conexion = obtener_conexion(":memory:")
    inicializar_base_de_datos(conexion)
    repo = RepositorioTareas(conexion)
    yield repo
    conexion.close()


def test_crear_y_obtener_tarea(repositorio: RepositorioTareas):
    """Debe guardar una tarea, asignar ID y recuperarla con tipos intactos."""
    limite = datetime(2026, 12, 31, 23, 59)
    nueva = Tarea(
        titulo="Configurar Docker",
        descripcion="Crear Dockerfile multi-stage",
        prioridad=PrioridadTarea.ALTA,
        fecha_limite=limite,
    )

    guardada = repositorio.crear(nueva)
    assert guardada.id is not None

    recuperada = repositorio.obtener_por_id(guardada.id)
    assert recuperada is not None
    assert recuperada.id == guardada.id
    assert recuperada.titulo == "Configurar Docker"
    assert recuperada.estado == EstadoTarea.TODO
    assert recuperada.prioridad == PrioridadTarea.ALTA
    assert recuperada.fecha_limite == limite


def test_listar_con_filtros_y_paginacion(repositorio: RepositorioTareas):
    """Debe filtrar por estado, prioridad y respetar limite/offset."""
    repositorio.crear(Tarea(titulo="T1", estado=EstadoTarea.TODO, prioridad=PrioridadTarea.BAJA))
    repositorio.crear(Tarea(titulo="T2", estado=EstadoTarea.IN_PROGRESS, prioridad=PrioridadTarea.ALTA))
    repositorio.crear(Tarea(titulo="T3", estado=EstadoTarea.IN_PROGRESS, prioridad=PrioridadTarea.URGENTE))
    repositorio.crear(Tarea(titulo="T4", estado=EstadoTarea.DONE, prioridad=PrioridadTarea.ALTA))

    en_progreso = repositorio.listar(estado=EstadoTarea.IN_PROGRESS)
    assert len(en_progreso) == 2

    altas_en_progreso = repositorio.listar(
        estado=EstadoTarea.IN_PROGRESS,
        prioridad=PrioridadTarea.ALTA,
    )
    assert len(altas_en_progreso) == 1
    assert altas_en_progreso[0].titulo == "T2"

    pagina = repositorio.listar(limite=2, offset=1)
    assert len(pagina) == 2


def test_actualizar_tarea_persiste_cambios(repositorio: RepositorioTareas):
    """Debe actualizar datos y estado en la base de datos."""
    tarea = repositorio.crear(Tarea(titulo="Borrador"))
    tarea.actualizar_datos(titulo="Versión final", prioridad=PrioridadTarea.URGENTE)
    tarea.mover_a(EstadoTarea.IN_PROGRESS)

    repositorio.actualizar(tarea)

    desde_bd = repositorio.obtener_por_id(tarea.id)
    assert desde_bd is not None
    assert desde_bd.titulo == "Versión final"
    assert desde_bd.estado == EstadoTarea.IN_PROGRESS
    assert desde_bd.prioridad == PrioridadTarea.URGENTE


def test_eliminar_tarea(repositorio: RepositorioTareas):
    """Debe eliminar una tarea existente y retornar False para IDs inexistentes."""
    tarea = repositorio.crear(Tarea(titulo="Temporal"))

    assert repositorio.eliminar(tarea.id) is True
    assert repositorio.obtener_por_id(tarea.id) is None
    assert repositorio.eliminar(9999) is False


def test_contar_por_estado(repositorio: RepositorioTareas):
    """Debe devolver el conteo por cada columna incluyendo 0 en las vacías."""
    repositorio.crear(Tarea(titulo="A", estado=EstadoTarea.TODO))
    repositorio.crear(Tarea(titulo="B", estado=EstadoTarea.TODO))
    repositorio.crear(Tarea(titulo="C", estado=EstadoTarea.DONE))

    conteo = repositorio.contar_por_estado()

    assert conteo[EstadoTarea.TODO] == 2
    assert conteo[EstadoTarea.DONE] == 1
    assert conteo[EstadoTarea.IN_PROGRESS] == 0
    assert conteo[EstadoTarea.REVIEW] == 0
    assert conteo[EstadoTarea.ARCHIVED] == 0
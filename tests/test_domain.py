"""
tests/test_domain.py
Pruebas unitarias de las entidades y reglas de negocio de Kanban.
"""

import pytest
from src.domain.exceptions import TareaInvalidaError, TransicionInvalidaError
from src.domain.models import EstadoTarea, PrioridadTarea, Tarea


def test_creacion_tarea_valida_con_valores_por_defecto():
    """Debe crear una tarea con estado TODO y prioridad MEDIA."""
    tarea = Tarea(titulo="Configurar CI/CD")
    assert tarea.id is None
    assert tarea.titulo == "Configurar CI/CD"
    assert tarea.estado == EstadoTarea.TODO
    assert tarea.prioridad == PrioridadTarea.MEDIA
    assert tarea.fecha_creacion is not None
    assert tarea.fecha_actualizacion is not None


def test_creacion_tarea_con_titulo_vacio_falla():
    """No debe permitir tareas con títulos vacíos o solo espacios."""
    with pytest.raises(TareaInvalidaError, match="no puede estar vacío"):
        Tarea(titulo="   ")


def test_transicion_estado_valida():
    """Debe permitir mover una tarea de TODO a IN_PROGRESS."""
    tarea = Tarea(titulo="Escribir tests")
    assert tarea.estado == EstadoTarea.TODO

    tarea.mover_a(EstadoTarea.IN_PROGRESS)
    assert tarea.estado == EstadoTarea.IN_PROGRESS


def test_transicion_estado_invalida_lanza_error():
    """No debe permitir saltos ilegales (ej. de TODO directo a DONE)."""
    tarea = Tarea(titulo="Desplegar producción")
    with pytest.raises(TransicionInvalidaError, match="Transición inválida"):
        tarea.mover_a(EstadoTarea.DONE)


def test_reactivacion_desde_archivado():
    """Una tarea archivada puede volver a TODO."""
    tarea = Tarea(titulo="Tarea vieja", estado=EstadoTarea.ARCHIVED)
    tarea.mover_a(EstadoTarea.TODO)
    assert tarea.estado == EstadoTarea.TODO

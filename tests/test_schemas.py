"""
tests/test_schemas.py
Pruebas unitarias de validación y serialización con Pydantic v2.
"""

from datetime import datetime
import pytest
from pydantic import ValidationError

from src.domain.models import EstadoTarea, PrioridadTarea, Tarea
from src.schemas.tarea import TareaCreate, TareaResponse, TareaUpdate


def test_tarea_create_valido_y_sanitizado():
    """Debe limpiar espacios laterales y asignar valores por defecto."""
    dto = TareaCreate(titulo="  Diseñar API REST  ", descripcion="  Usar FastAPI  ")

    assert dto.titulo == "Diseñar API REST"
    assert dto.descripcion == "Usar FastAPI"
    assert dto.prioridad == PrioridadTarea.MEDIA
    assert dto.fecha_limite is None


def test_tarea_create_rechaza_solo_espacios():
    """Debe lanzar ValidationError si el título son solo espacios."""
    with pytest.raises(ValidationError):
        TareaCreate(titulo="     ")


def test_tarea_create_rechaza_prioridad_inexistente():
    """Debe rechazar valores fuera del Enum PrioridadTarea."""
    with pytest.raises(ValidationError):
        TareaCreate(titulo="Revisar logs", prioridad="CRITICA_EXTREMA")


def test_tarea_update_permite_campos_parciales():
    """Debe permitir actualizar un solo campo dejando el resto en None."""
    dto = TareaUpdate(prioridad=PrioridadTarea.URGENTE)

    assert dto.titulo is None
    assert dto.descripcion is None
    assert dto.prioridad == PrioridadTarea.URGENTE


def test_tarea_update_rechaza_titulo_en_blanco():
    """Si se envía título en actualización parcial, no puede estar vacío."""
    with pytest.raises(ValidationError):
        TareaUpdate(titulo="   ")


def test_tarea_response_desde_entidad_dominio():
    """Debe serializar automáticamente una entidad Tarea usando from_attributes."""
    ahora = datetime.now()
    entidad = Tarea(
        id=42,
        titulo="Configurar Swagger",
        descripcion="Documentar endpoints",
        estado=EstadoTarea.IN_PROGRESS,
        prioridad=PrioridadTarea.ALTA,
        fecha_creacion=ahora,
        fecha_actualizacion=ahora,
    )

    respuesta = TareaResponse.model_validate(entidad)

    assert respuesta.id == 42
    assert respuesta.titulo == "Configurar Swagger"
    assert respuesta.estado == EstadoTarea.IN_PROGRESS
    assert respuesta.prioridad == PrioridadTarea.ALTA
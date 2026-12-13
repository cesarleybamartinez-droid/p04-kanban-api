"""
src/domain/exceptions.py
Excepciones de dominio específicas para el sistema Kanban.
"""

class KanbanError(Exception):
    """Excepción base de la que heredan todos los errores de negocio de Kanban."""
    pass

class TareaNoEncontradaError(KanbanError):
    """Lanzada cuando se intenta operar sobre una tarea inexistente (HTTP 404)."""
    pass

class TransicionInvalidaError(KanbanError):
    """Lanzada cuando el estado al que se quiere mover una tarea no es válido (HTTP 400)."""
    pass

class TareaInvalidaError(KanbanError):
    """Lanzada cuando los datos de una tarea violan las invariantes del dominio."""
    pass
"""
tests/test_api.py
Pruebas de integración HTTP extremo a extremo con FastAPI TestClient y SQLite en memoria.
"""

from fastapi.testclient import TestClient
import pytest

from main import crear_app
from src.api.dependencies import obtener_servicio
from src.persistence.database import inicializar_base_de_datos, obtener_conexion
from src.persistence.repository import RepositorioTareas
from src.services.kanban_service import KanbanService


@pytest.fixture
def client():
    """Entrega un cliente HTTP conectado a una BD SQLite efímera en memoria."""
    conexion = obtener_conexion(":memory:")
    inicializar_base_de_datos(conexion)
    servicio_prueba = KanbanService(RepositorioTareas(conexion))

    app = crear_app(inicializar_bd=False)
    app.dependency_overrides[obtener_servicio] = lambda: servicio_prueba

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    conexion.close()


def test_healthcheck(client: TestClient):
    """GET /health debe responder 200 OK."""
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok", "service": "p04-kanban-api"}


def test_ciclo_vida_crud_tarea(client: TestClient):
    """Debe crear (201), consultar (200), editar (200), eliminar (204) y luego dar 404."""
    # 1. Crear
    creacion = client.post(
        "/api/v1/tareas",
        json={
            "titulo": "Configurar pipeline CI",
            "descripcion": "Agregar GitHub Actions con pytest",
            "prioridad": "ALTA",
        },
    )
    assert creacion.status_code == 201
    datos = creacion.json()
    tarea_id = datos["id"]
    assert datos["estado"] == "TODO"
    assert datos["prioridad"] == "ALTA"

    # 2. Consultar por ID
    consulta = client.get(f"/api/v1/tareas/{tarea_id}")
    assert consulta.status_code == 200
    assert consulta.json()["titulo"] == "Configurar pipeline CI"

    # 3. Editar parcialmente (PATCH)
    edicion = client.patch(
        f"/api/v1/tareas/{tarea_id}",
        json={"prioridad": "URGENTE"},
    )
    assert edicion.status_code == 200
    assert edicion.json()["prioridad"] == "URGENTE"
    assert edicion.json()["titulo"] == "Configurar pipeline CI"

    # 4. Eliminar (204 No Content)
    borrado = client.delete(f"/api/v1/tareas/{tarea_id}")
    assert borrado.status_code == 204

    # 5. Confirmar que ya no existe (404 Not Found)
    despues = client.get(f"/api/v1/tareas/{tarea_id}")
    assert despues.status_code == 404


def test_mover_tarea_transicion_valida_e_invalida(client: TestClient):
    """Un salto ilegal debe devolver 409 Conflict; un salto válido 200 OK."""
    tarea_id = client.post(
        "/api/v1/tareas",
        json={"titulo": "Validar máquina de estados"},
    ).json()["id"]

    # Ilegal: TODO -> DONE directo
    ilegal = client.patch(
        f"/api/v1/tareas/{tarea_id}/estado",
        json={"nuevo_estado": "DONE"},
    )
    assert ilegal.status_code == 409
    assert "Transición inválida" in ilegal.json()["detail"]

    # Válido: TODO -> IN_PROGRESS
    valido = client.patch(
        f"/api/v1/tareas/{tarea_id}/estado",
        json={"nuevo_estado": "IN_PROGRESS"},
    )
    assert valido.status_code == 200
    assert valido.json()["estado"] == "IN_PROGRESS"


def test_listar_con_filtros_y_resumen_tablero(client: TestClient):
    """Debe filtrar por estado/prioridad y devolver conteo correcto en /resumen."""
    t1 = client.post("/api/v1/tareas", json={"titulo": "T1", "prioridad": "BAJA"}).json()["id"]
    client.post("/api/v1/tareas", json={"titulo": "T2", "prioridad": "URGENTE"})
    client.patch(f"/api/v1/tareas/{t1}/estado", json={"nuevo_estado": "IN_PROGRESS"})

    # Filtro por estado y prioridad
    filtradas = client.get("/api/v1/tareas", params={"estado": "TODO", "prioridad": "URGENTE"})
    assert filtradas.status_code == 200
    assert len(filtradas.json()) == 1
    assert filtradas.json()[0]["titulo"] == "T2"

    # Resumen del tablero
    resumen = client.get("/api/v1/tareas/resumen")
    assert resumen.status_code == 200
    cuerpo = resumen.json()
    assert cuerpo["total"] == 2
    assert cuerpo["por_estado"]["TODO"] == 1
    assert cuerpo["por_estado"]["IN_PROGRESS"] == 1
    assert cuerpo["por_estado"]["DONE"] == 0


def test_validacion_pydantic_devuelve_422(client: TestClient):
    """Datos inválidos deben ser bloqueados por Pydantic con HTTP 422."""
    respuesta = client.post(
        "/api/v1/tareas",
        json={"titulo": "   ", "prioridad": "INVENTADA"},
    )
    assert respuesta.status_code == 422


def test_tarea_inexistente_devuelve_404(client: TestClient):
    """Operar sobre un ID inexistente debe devolver HTTP 404."""
    assert client.get("/api/v1/tareas/9999").status_code == 404
    assert client.patch("/api/v1/tareas/9999", json={"titulo": "X"}).status_code == 404
    assert client.delete("/api/v1/tareas/9999").status_code == 404
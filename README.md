# P04: API RESTful de Tablero Kanban (FastAPI + Pydantic v2 + SQLite)

[![Python Version](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-009688.svg)](https://fastapi.tiangolo.com/)
[![Testing: Pytest](https://img.shields.io/badge/pytest-28%20passed-brightgreen.svg)](https://docs.pytest.org/)
[![Coverage](https://img.shields.io/badge/coverage-97%25-brightgreen.svg)](https://coverage.readthedocs.io/)
[![Security: Bandit](https://img.shields.io/badge/security-bandit%20passed-success.svg)](https://github.com/PyCQA/bandit)

API RESTful modular y de alto rendimiento para gestionar tareas en un **Tablero Kanban**, construida bajo **Clean Architecture** con máquina de estados finitos, validación estricta con **Pydantic v2**, documentación interactiva **OpenAPI / Swagger UI** y persistencia relacional con **SQLite nativo**.

---

## Características Principales

- **CRUD Completo RESTful:** Creación, consulta individual, listado con filtros, actualización parcial (`PATCH`) y eliminación (`DELETE`).
- **Máquina de Estados Finitos (Workflow Kanban):** Controla las transiciones legales entre columnas (`TODO` -> `IN_PROGRESS` -> `REVIEW` -> `DONE` -> `ARCHIVED`), devolviendo `409 Conflict` ante saltos ilegales.
- **Filtros Dinámicos y Paginación:** Filtrado opcional por `estado` y `prioridad`, además de `limite` y `offset` con consultas SQL 100% parametrizadas.
- **Resumen del Tablero (`/resumen`):** Agregación SQL (`GROUP BY`) que entrega el conteo total y la distribución de tarjetas por columna.
- **Validación en Frontera con Pydantic v2:** Sanitización de texto, validación de Enums y respuestas automáticas `422 Unprocessable Entity`.
- **Manejadores Globales de Excepciones:** Traducción centralizada de errores de dominio a códigos HTTP semánticos (`400`, `404`, `409`).
- **Inyección de Dependencias (`Depends` + `yield`):** Gestión automática del ciclo de vida de conexiones SQLite por petición y aislamiento total en pruebas con `:memory:`.

---

## Flujo de Estados del Tablero Kanban

```text
    ┌──────┐       ┌─────────────┐       ┌────────┐       ┌──────┐
    │ TODO │  ──>  │ IN_PROGRESS │  ──>  │ REVIEW │  ──>  │ DONE │
    └──────┘       └─────────────┘       └────────┘       └──────┘
        │                 │                  │               │
        └─────────────────┴──────────────────┴───────────────┘
                                  │
                                  ▼
                            ┌──────────┐
                            │ ARCHIVED │  ──> (Reactivación hacia TODO)
                            └──────────┘
```

---

## Endpoints de la API (v1)

| Método   | Ruta                               | Descripción                                                          |   Código Éxito   |
| :------- | :--------------------------------- | :------------------------------------------------------------------- | :--------------: |
| `GET`    | `/health`                          | Verifica el estado de salud del servicio                             |     `200 OK`     |
| `POST`   | `/api/v1/tareas`                   | Crea una nueva tarea (inicia en `TODO`)                              |  `201 Created`   |
| `GET`    | `/api/v1/tareas`                   | Lista tareas con filtros (`estado`, `prioridad`, `limite`, `offset`) |     `200 OK`     |
| `GET`    | `/api/v1/tareas/resumen`           | Devuelve el total global y conteo por columna                        |     `200 OK`     |
| `GET`    | `/api/v1/tareas/{tarea_id}`        | Obtiene el detalle de una tarea por ID                               |     `200 OK`     |
| `PATCH`  | `/api/v1/tareas/{tarea_id}`        | Actualiza parcialmente título, descripción, prioridad o fecha límite |     `200 OK`     |
| `PATCH`  | `/api/v1/tareas/{tarea_id}/estado` | Mueve la tarea a otra columna validando la máquina de estados        |     `200 OK`     |
| `DELETE` | `/api/v1/tareas/{tarea_id}`        | Elimina una tarea definitivamente                                    | `204 No Content` |

---

## Arquitectura de Software

```text
p04_kanban_api/
├── data/
│   └── .gitkeep                    # Carpeta de persistencia local (kanban.db ignorado en Git)
├── src/
│   ├── domain/                     # Capa 1: Entidades, Enums, Excepciones y Máquina de Estados
│   │   ├── __init__.py
│   │   ├── exceptions.py
│   │   └── models.py
│   ├── schemas/                    # Capa 2: Contratos HTTP (DTOs) con Pydantic v2
│   │   ├── __init__.py
│   │   └── tarea.py
│   ├── persistence/                # Capa 3: SQLite nativo, DDL, Índices y Patrón Repositorio
│   │   ├── __init__.py
│   │   ├── database.py
│   │   └── repository.py
│   ├── services/                   # Capa 4: Orquestación de Casos de Uso (KanbanService)
│   │   ├── __init__.py
│   │   └── kanban_service.py
│   └── api/                        # Capa 5: FastAPI, Inyección de Dependencias y Routers v1
│       ├── __init__.py
│       ├── dependencies.py
│       └── v1/
│           ├── __init__.py
│           ├── router.py
│           └── endpoints/
│               ├── __init__.py
│               └── tareas.py
├── tests/                          # Suite de pruebas automatizadas (28 tests)
│   ├── test_domain.py              # 5 pruebas unitarias de dominio y máquina de estados
│   ├── test_schemas.py             # 6 pruebas de validación y serialización Pydantic v2
│   ├── test_repository.py          # 5 pruebas SQLite en memoria (:memory:)
│   ├── test_services.py            # 6 pruebas de integración de KanbanService
│   └── test_api.py                 # 6 pruebas E2E HTTP con FastAPI TestClient
├── main.py                         # Fábrica FastAPI, Lifespan y Exception Handlers globales
├── pyproject.toml
├── .gitignore
└── README.md
```

---

## Esquema de Base de Datos (SQLite)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS tareas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    descripcion TEXT NOT NULL DEFAULT '',
    estado TEXT NOT NULL CHECK (
        estado IN ('TODO', 'IN_PROGRESS', 'REVIEW', 'DONE', 'ARCHIVED')
    ),
    prioridad TEXT NOT NULL CHECK (
        prioridad IN ('BAJA', 'MEDIA', 'ALTA', 'URGENTE')
    ),
    fecha_creacion TEXT NOT NULL,
    fecha_actualizacion TEXT NOT NULL,
    fecha_limite TEXT
);

CREATE INDEX IF NOT EXISTS idx_tareas_estado ON tareas (estado);
CREATE INDEX IF NOT EXISTS idx_tareas_prioridad ON tareas (prioridad);
```

---

## Aseguramiento de Calidad y Seguridad (QA)

1. **Pruebas Automatizadas (`pytest`):**
   - **28 de 28 pruebas pasadas** (`100% pass rate`) cubriendo dominio, esquemas, persistencia en memoria, servicios y endpoints HTTP reales con `TestClient`.
2. **Cobertura de Código (`coverage`):**
   - **97% de cobertura total** (100% en endpoints, repositorio, base de datos y capa de servicios).
3. **Auditoría Estática de Seguridad (`bandit`):**
   - **0 vulnerabilidades detectadas** en **678 líneas de código** (`Undefined: 0 | Low: 0 | Medium: 0 | High: 0`).

---

## Instalación y Uso

### 1. Clonar el repositorio

```bash
git clone https://github.com/cesarleybamartinez-droid/p04-kanban-api.git
cd p04-kanban-api
```

### 2. Instalar dependencias

```bash
pip install fastapi uvicorn pydantic httpx pytest coverage bandit
```

### 3. Ejecutar servidor local y abrir Swagger UI

```bash
uvicorn main:app --reload
```

Abre en tu navegador:

- **Swagger UI (Interactivo):** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **Healthcheck:** `http://127.0.0.1:8000/health`

### 4. Ejecutar pruebas, cobertura y seguridad

```bash
python -m pytest -v
coverage run -m pytest
coverage report -m
bandit -r src main.py
```

---

## Autor

Desarrollado por **Cesar Leyba Martinez**.

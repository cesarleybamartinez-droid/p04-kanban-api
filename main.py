"""
main.py
Punto de entrada de la API RESTful del Tablero Kanban (FastAPI).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.api.dependencies import RUTA_BD_POR_DEFECTO
from src.api.v1.router import api_v1_router
from src.domain.exceptions import (
    TareaInvalidaError,
    TareaNoEncontradaError,
    TransicionInvalidaError,
)
from src.persistence.database import inicializar_base_de_datos, obtener_conexion


def crear_app(inicializar_bd: bool = True) -> FastAPI:
    """Fábrica de la aplicación FastAPI (facilita pruebas aisladas)."""

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if inicializar_bd:
            RUTA_BD_POR_DEFECTO.parent.mkdir(parents=True, exist_ok=True)
            conexion = obtener_conexion(str(RUTA_BD_POR_DEFECTO))
            try:
                inicializar_base_de_datos(conexion)
            finally:
                conexion.close()
        yield

    app = FastAPI(
        title="P04: API RESTful de Tablero Kanban",
        description=(
            "API modular con FastAPI, Pydantic v2 y SQLite para gestionar "
            "tareas con máquina de estados, filtros y métricas por columna."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    # Manejadores globales: traducen errores de dominio a códigos HTTP estándar
    @app.exception_handler(TareaNoEncontradaError)
    async def manejar_no_encontrada(_: Request, exc: TareaNoEncontradaError):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(TransicionInvalidaError)
    async def manejar_transicion_invalida(_: Request, exc: TransicionInvalidaError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(TareaInvalidaError)
    async def manejar_tarea_invalida(_: Request, exc: TareaInvalidaError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": str(exc)},
        )

    @app.get("/health", tags=["Sistema"], summary="Verificar estado de salud de la API")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok", "service": "p04-kanban-api"}

    app.include_router(api_v1_router)
    return app


app = crear_app()
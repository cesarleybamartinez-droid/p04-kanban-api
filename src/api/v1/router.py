"""
src/api/v1/router.py
Agrupador principal de endpoints de la API v1.
"""

from fastapi import APIRouter

from src.api.v1.endpoints.tareas import router as tareas_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(tareas_router)
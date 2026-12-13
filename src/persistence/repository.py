"""
src/persistence/repository.py
Patrón Repositorio: traduce entidades Tarea a filas SQLite y viceversa.
"""

from datetime import datetime
import sqlite3
from typing import Optional

from src.domain.models import EstadoTarea, PrioridadTarea, Tarea


class RepositorioTareas:
    """Gestiona el CRUD, filtros, paginación y agregaciones de tareas en SQLite."""

    def __init__(self, conexion: sqlite3.Connection) -> None:
        self.conexion = conexion

    def _fila_a_entidad(self, fila: sqlite3.Row) -> Tarea:
        """Convierte una fila sqlite3.Row en una entidad Tarea del dominio."""
        return Tarea(
            id=fila["id"],
            titulo=fila["titulo"],
            descripcion=fila["descripcion"],
            estado=EstadoTarea(fila["estado"]),
            prioridad=PrioridadTarea(fila["prioridad"]),
            fecha_creacion=datetime.fromisoformat(fila["fecha_creacion"]),
            fecha_actualizacion=datetime.fromisoformat(fila["fecha_actualizacion"]),
            fecha_limite=(
                datetime.fromisoformat(fila["fecha_limite"])
                if fila["fecha_limite"] is not None
                else None
            ),
        )

    def crear(self, tarea: Tarea) -> Tarea:
        """Inserta una nueva tarea y retorna la entidad con su ID asignado."""
        sql = """
            INSERT INTO tareas (
                titulo, descripcion, estado, prioridad,
                fecha_creacion, fecha_actualizacion, fecha_limite
            )
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """
        fecha_limite_iso = (
            tarea.fecha_limite.isoformat() if tarea.fecha_limite is not None else None
        )
        with self.conexion:
            cursor = self.conexion.execute(
                sql,
                (
                    tarea.titulo,
                    tarea.descripcion,
                    tarea.estado.value,
                    tarea.prioridad.value,
                    tarea.fecha_creacion.isoformat(),
                    tarea.fecha_actualizacion.isoformat(),
                    fecha_limite_iso,
                ),
            )
            tarea.id = cursor.lastrowid
        return tarea

    def obtener_por_id(self, tarea_id: int) -> Optional[Tarea]:
        """Busca una tarea por su ID. Retorna None si no existe."""
        sql = """
            SELECT id, titulo, descripcion, estado, prioridad,
                   fecha_creacion, fecha_actualizacion, fecha_limite
            FROM tareas
            WHERE id = ?;
        """
        fila = self.conexion.execute(sql, (tarea_id,)).fetchone()
        return self._fila_a_entidad(fila) if fila is not None else None

    def listar(
        self,
        estado: Optional[EstadoTarea] = None,
        prioridad: Optional[PrioridadTarea] = None,
        limite: int = 50,
        offset: int = 0,
    ) -> list[Tarea]:
        """Lista tareas aplicando filtros opcionales y paginación."""
        sql = """
            SELECT id, titulo, descripcion, estado, prioridad,
                   fecha_creacion, fecha_actualizacion, fecha_limite
            FROM tareas
            WHERE (? IS NULL OR estado = ?)
              AND (? IS NULL OR prioridad = ?)
            ORDER BY id DESC
            LIMIT ? OFFSET ?;
        """
        estado_val = estado.value if estado is not None else None
        prioridad_val = prioridad.value if prioridad is not None else None

        filas = self.conexion.execute(
            sql,
            (estado_val, estado_val, prioridad_val, prioridad_val, limite, offset),
        ).fetchall()
        return [self._fila_a_entidad(fila) for fila in filas]

    def actualizar(self, tarea: Tarea) -> Tarea:
        """Persiste los cambios de una tarea existente en base de datos."""
        sql = """
            UPDATE tareas
            SET titulo = ?,
                descripcion = ?,
                estado = ?,
                prioridad = ?,
                fecha_actualizacion = ?,
                fecha_limite = ?
            WHERE id = ?;
        """
        fecha_limite_iso = (
            tarea.fecha_limite.isoformat() if tarea.fecha_limite is not None else None
        )
        with self.conexion:
            self.conexion.execute(
                sql,
                (
                    tarea.titulo,
                    tarea.descripcion,
                    tarea.estado.value,
                    tarea.prioridad.value,
                    tarea.fecha_actualizacion.isoformat(),
                    fecha_limite_iso,
                    tarea.id,
                ),
            )
        return tarea

    def eliminar(self, tarea_id: int) -> bool:
        """Elimina una tarea por ID. Retorna True si existía y fue borrada."""
        with self.conexion:
            cursor = self.conexion.execute(
                "DELETE FROM tareas WHERE id = ?;", (tarea_id,)
            )
            return cursor.rowcount > 0

    def contar_por_estado(self) -> dict[EstadoTarea, int]:
        """Cuenta cuántas tareas existen en cada columna del tablero Kanban."""
        conteo: dict[EstadoTarea, int] = {estado: 0 for estado in EstadoTarea}
        sql = "SELECT estado, COUNT(*) AS total FROM tareas GROUP BY estado;"
        filas = self.conexion.execute(sql).fetchall()

        for fila in filas:
            conteo[EstadoTarea(fila["estado"])] = fila["total"]
        return conteo
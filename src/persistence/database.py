"""
src/persistence/database.py
Configuración de conexión SQLite y definición del esquema relacional (DDL).
"""

import sqlite3


def obtener_conexion(ruta_bd: str) -> sqlite3.Connection:
    """Abre una conexión SQLite configurada para APIs y pruebas."""
    conexion = sqlite3.connect(ruta_bd, check_same_thread=False)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON;")
    return conexion


def inicializar_base_de_datos(conexion: sqlite3.Connection) -> None:
    """Crea la tabla de tareas y los índices de consulta si no existen."""
    with conexion:
        conexion.execute(
            """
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
            """
        )
        conexion.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_tareas_estado
            ON tareas (estado);
            """
        )
        conexion.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_tareas_prioridad
            ON tareas (prioridad);
            """
        )
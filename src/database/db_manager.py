"""
Gestor de base de datos SQLite para EvaluaLite.

Reemplaza el almacenamiento ad-hoc en JSON (`database.py`) por persistencia
real en SQLite, con tablas para Estudiantes, Usuarios y Evaluaciones.

Decisiones de diseno:
- Se abre y cierra una conexion por operacion (en vez de mantener una
  conexion persistente). Para una app de escritorio de un solo usuario, el
  costo de abrir conexion es despreciable, y este enfoque es thread-safe por
  construccion (cada hilo obtiene su propia conexion), evitando los problemas
  de `check_same_thread` que suelen aparecer cuando Tkinter dispara llamadas
  a la BD desde hilos secundarios (ver chat_panel.py).
- Todas las consultas usan parametros (`?`), nunca f-strings, para evitar
  inyeccion SQL (hallazgo de seguridad senalado en audit_report.md).
- Claves foraneas activadas explicitamente (SQLite las trae deshabilitadas
  por defecto).
- `row_factory = sqlite3.Row` para poder acceder a columnas por nombre desde
  `models.py` (`row["nombre_completo"]`, etc.) en vez de por indice.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import List, Optional

from src.app_config import DATABASE_FILE
from src.database.models import Estudiante, Usuario, Evaluacion
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DatabaseError(Exception):
    """Excepcion especifica para errores de la capa de persistencia.

    Se usa en vez de dejar propagar sqlite3.Error directamente, para que las
    capas superiores (GUI) puedan capturar un tipo de excepcion propio del
    dominio de la aplicacion (consistente con el hallazgo del audit_report.md
    que pedia excepciones tipadas en vez de strings de error).
    """


class DBManager:
    """
    Punto unico de acceso a la base de datos SQLite de EvaluaLite.

    Uso tipico:
        db = DBManager()
        estudiante_id = db.crear_estudiante(Estudiante(nombre_completo="Ana Pérez"))
        evaluacion_id = db.crear_evaluacion(Evaluacion(estudiante_id=estudiante_id, contenido="..."))
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or str(DATABASE_FILE)
        # Asegura que exista el directorio contenedor (p.ej. ./data/)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._crear_tablas()

    # ------------------------------------------------------------------ #
    # Conexion / esquema
    # ------------------------------------------------------------------ #

    @contextmanager
    def _conexion(self):
        """
        Context manager que entrega una conexion SQLite configurada
        (row_factory, foreign_keys) y garantiza commit/close/rollback.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"Error de base de datos: {e}")
            raise DatabaseError(str(e)) from e
        finally:
            conn.close()

    def _crear_tablas(self) -> None:
        """Crea las tablas si no existen (idempotente, seguro de llamar siempre)."""
        ddl = """
        CREATE TABLE IF NOT EXISTS estudiantes (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_completo         TEXT NOT NULL,
            run                     TEXT,
            fecha_nacimiento        TEXT,
            curso_actual            TEXT,
            establecimiento         TEXT,
            region                  TEXT,
            comuna                  TEXT,
            diagnostico_principal   TEXT,
            tipo_nee                TEXT DEFAULT 'Sin definir',
            creado_en               TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS usuarios (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_completo     TEXT NOT NULL,
            rol                 TEXT NOT NULL,
            profesion           TEXT,
            correo              TEXT UNIQUE,
            telefono            TEXT,
            activo              INTEGER NOT NULL DEFAULT 1,
            creado_en           TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS evaluaciones (
            id                              INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id                   INTEGER NOT NULL,
            usuario_id                      INTEGER,
            contenido                       TEXT NOT NULL,
            pauta_aplicada                  TEXT,
            modelo_ia_usado                 TEXT,
            fecha_evaluacion                TEXT NOT NULL,
            fecha_consentimiento_familia    TEXT,
            fecha_proxima_revaluacion       TEXT,
            equipo_evaluador                TEXT,
            estado                          TEXT NOT NULL DEFAULT 'borrador',
            ruta_pdf_exportado              TEXT,
            creado_en                       TEXT NOT NULL,
            FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_evaluaciones_estudiante
            ON evaluaciones(estudiante_id);
        CREATE INDEX IF NOT EXISTS idx_estudiantes_run
            ON estudiantes(run);
        """
        try:
            with self._conexion() as conn:
                conn.executescript(ddl)
            logger.info(f"Esquema de base de datos listo en: {self.db_path}")
        except DatabaseError:
            logger.error("No se pudo inicializar el esquema de la base de datos.")
            raise

    # ------------------------------------------------------------------ #
    # Estudiantes
    # ------------------------------------------------------------------ #

    def crear_estudiante(self, estudiante: Estudiante) -> int:
        """Inserta un estudiante y devuelve su id."""
        with self._conexion() as conn:
            cur = conn.execute(
                """
                INSERT INTO estudiantes
                    (nombre_completo, run, fecha_nacimiento, curso_actual,
                     establecimiento, region, comuna, diagnostico_principal,
                     tipo_nee, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    estudiante.nombre_completo, estudiante.run,
                    estudiante.fecha_nacimiento, estudiante.curso_actual,
                    estudiante.establecimiento, estudiante.region,
                    estudiante.comuna, estudiante.diagnostico_principal,
                    estudiante.tipo_nee, estudiante.creado_en,
                ),
            )
            return cur.lastrowid

    def obtener_estudiante(self, estudiante_id: int) -> Optional[Estudiante]:
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM estudiantes WHERE id = ?", (estudiante_id,)
            ).fetchone()
            return Estudiante.from_row(row) if row else None

    def buscar_estudiante_por_run(self, run: str) -> Optional[Estudiante]:
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM estudiantes WHERE run = ?", (run,)
            ).fetchone()
            return Estudiante.from_row(row) if row else None

    def buscar_estudiantes_por_nombre(self, texto: str) -> List[Estudiante]:
        """Busqueda parcial e insensible a mayusculas por nombre."""
        with self._conexion() as conn:
            rows = conn.execute(
                "SELECT * FROM estudiantes WHERE nombre_completo LIKE ? ORDER BY nombre_completo",
                (f"%{texto}%",),
            ).fetchall()
            return [Estudiante.from_row(r) for r in rows]

    def listar_estudiantes(self) -> List[Estudiante]:
        with self._conexion() as conn:
            rows = conn.execute(
                "SELECT * FROM estudiantes ORDER BY nombre_completo"
            ).fetchall()
            return [Estudiante.from_row(r) for r in rows]

    def actualizar_estudiante(self, estudiante: Estudiante) -> None:
        if estudiante.id is None:
            raise DatabaseError("No se puede actualizar un estudiante sin id.")
        with self._conexion() as conn:
            conn.execute(
                """
                UPDATE estudiantes SET
                    nombre_completo = ?, run = ?, fecha_nacimiento = ?,
                    curso_actual = ?, establecimiento = ?, region = ?,
                    comuna = ?, diagnostico_principal = ?, tipo_nee = ?
                WHERE id = ?
                """,
                (
                    estudiante.nombre_completo, estudiante.run,
                    estudiante.fecha_nacimiento, estudiante.curso_actual,
                    estudiante.establecimiento, estudiante.region,
                    estudiante.comuna, estudiante.diagnostico_principal,
                    estudiante.tipo_nee, estudiante.id,
                ),
            )

    def eliminar_estudiante(self, estudiante_id: int) -> None:
        """Elimina un estudiante y, en cascada, sus evaluaciones asociadas."""
        with self._conexion() as conn:
            conn.execute("DELETE FROM estudiantes WHERE id = ?", (estudiante_id,))

    def obtener_o_crear_estudiante(self, nombre_completo: str, run: Optional[str] = None) -> Estudiante:
        """
        Utilidad para el flujo de 'Guardar': si ya existe un estudiante con ese
        RUN, lo reutiliza; si no, crea uno nuevo. Evita duplicar estudiantes
        cuando el usuario guarda varias evaluaciones de la misma persona.
        """
        if run:
            existente = self.buscar_estudiante_por_run(run)
            if existente:
                return existente
        nuevo = Estudiante(nombre_completo=nombre_completo, run=run)
        nuevo.id = self.crear_estudiante(nuevo)
        return nuevo

    # ------------------------------------------------------------------ #
    # Usuarios
    # ------------------------------------------------------------------ #

    def crear_usuario(self, usuario: Usuario) -> int:
        with self._conexion() as conn:
            cur = conn.execute(
                """
                INSERT INTO usuarios
                    (nombre_completo, rol, profesion, correo, telefono, activo, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario.nombre_completo, usuario.rol, usuario.profesion,
                    usuario.correo, usuario.telefono, int(usuario.activo),
                    usuario.creado_en,
                ),
            )
            return cur.lastrowid

    def obtener_usuario(self, usuario_id: int) -> Optional[Usuario]:
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM usuarios WHERE id = ?", (usuario_id,)
            ).fetchone()
            return Usuario.from_row(row) if row else None

    def buscar_usuario_por_nombre(self, nombre_completo: str) -> Optional[Usuario]:
        """Busqueda exacta (case-insensitive) por nombre completo."""
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM usuarios WHERE LOWER(nombre_completo) = LOWER(?)",
                (nombre_completo,),
            ).fetchone()
            return Usuario.from_row(row) if row else None

    def obtener_o_crear_usuario(self, nombre_completo: str, rol: str, profesion: Optional[str] = None) -> Usuario:
        """Reutiliza un usuario existente por nombre, o crea uno nuevo si no existe."""
        existente = self.buscar_usuario_por_nombre(nombre_completo)
        if existente:
            return existente
        nuevo = Usuario(nombre_completo=nombre_completo, rol=rol, profesion=profesion)
        nuevo.id = self.crear_usuario(nuevo)
        return nuevo

    def buscar_usuario_por_correo(self, correo: str) -> Optional[Usuario]:
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM usuarios WHERE correo = ?", (correo,)
            ).fetchone()
            return Usuario.from_row(row) if row else None

    def listar_usuarios(self, solo_activos: bool = True) -> List[Usuario]:
        with self._conexion() as conn:
            query = "SELECT * FROM usuarios"
            if solo_activos:
                query += " WHERE activo = 1"
            query += " ORDER BY nombre_completo"
            rows = conn.execute(query).fetchall()
            return [Usuario.from_row(r) for r in rows]

    def actualizar_usuario(self, usuario: Usuario) -> None:
        if usuario.id is None:
            raise DatabaseError("No se puede actualizar un usuario sin id.")
        with self._conexion() as conn:
            conn.execute(
                """
                UPDATE usuarios SET
                    nombre_completo = ?, rol = ?, profesion = ?,
                    correo = ?, telefono = ?, activo = ?
                WHERE id = ?
                """,
                (
                    usuario.nombre_completo, usuario.rol, usuario.profesion,
                    usuario.correo, usuario.telefono, int(usuario.activo),
                    usuario.id,
                ),
            )

    # ------------------------------------------------------------------ #
    # Evaluaciones
    # ------------------------------------------------------------------ #

    def crear_evaluacion(self, evaluacion: Evaluacion) -> int:
        with self._conexion() as conn:
            cur = conn.execute(
                """
                INSERT INTO evaluaciones
                    (estudiante_id, usuario_id, contenido, pauta_aplicada,
                     modelo_ia_usado, fecha_evaluacion, fecha_consentimiento_familia,
                     fecha_proxima_revaluacion, equipo_evaluador, estado,
                     ruta_pdf_exportado, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluacion.estudiante_id, evaluacion.usuario_id,
                    evaluacion.contenido, evaluacion.pauta_aplicada,
                    evaluacion.modelo_ia_usado, evaluacion.fecha_evaluacion,
                    evaluacion.fecha_consentimiento_familia,
                    evaluacion.fecha_proxima_revaluacion,
                    json.dumps(evaluacion.equipo_evaluador, ensure_ascii=False),
                    evaluacion.estado, evaluacion.ruta_pdf_exportado,
                    evaluacion.creado_en,
                ),
            )
            return cur.lastrowid

    def obtener_evaluacion(self, evaluacion_id: int) -> Optional[Evaluacion]:
        with self._conexion() as conn:
            row = conn.execute(
                "SELECT * FROM evaluaciones WHERE id = ?", (evaluacion_id,)
            ).fetchone()
            return Evaluacion.from_row(row) if row else None

    def listar_evaluaciones_por_estudiante(self, estudiante_id: int) -> List[Evaluacion]:
        with self._conexion() as conn:
            rows = conn.execute(
                "SELECT * FROM evaluaciones WHERE estudiante_id = ? ORDER BY fecha_evaluacion DESC",
                (estudiante_id,),
            ).fetchall()
            return [Evaluacion.from_row(r) for r in rows]

    def listar_evaluaciones_recientes(self, limite: int = 50) -> List[Evaluacion]:
        with self._conexion() as conn:
            rows = conn.execute(
                "SELECT * FROM evaluaciones ORDER BY creado_en DESC LIMIT ?",
                (limite,),
            ).fetchall()
            return [Evaluacion.from_row(r) for r in rows]

    def actualizar_estado_evaluacion(self, evaluacion_id: int, estado: str) -> None:
        with self._conexion() as conn:
            conn.execute(
                "UPDATE evaluaciones SET estado = ? WHERE id = ?",
                (estado, evaluacion_id),
            )

    def actualizar_ruta_pdf(self, evaluacion_id: int, ruta_pdf: str) -> None:
        with self._conexion() as conn:
            conn.execute(
                "UPDATE evaluaciones SET ruta_pdf_exportado = ?, estado = 'exportada' WHERE id = ?",
                (ruta_pdf, evaluacion_id),
            )

    def eliminar_evaluacion(self, evaluacion_id: int) -> None:
        with self._conexion() as conn:
            conn.execute("DELETE FROM evaluaciones WHERE id = ?", (evaluacion_id,))

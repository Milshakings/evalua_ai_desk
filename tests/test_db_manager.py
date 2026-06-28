"""
Pruebas automatizadas (pytest) para src/database/db_manager.py y models.py.

Ejecutar con:  pytest tests/test_db_manager.py -v
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from src.database.db_manager import DBManager, DatabaseError
from src.database.models import Estudiante, Usuario, Evaluacion, RolUsuario, TipoNEE


@pytest.fixture
def db(tmp_path):
    """Crea una base de datos SQLite temporal y aislada para cada prueba."""
    return DBManager(db_path=str(tmp_path / "test_evalualite.db"))


# --------------------------------------------------------------------------- #
# Estudiantes
# --------------------------------------------------------------------------- #

def test_crear_y_obtener_estudiante(db):
    est = Estudiante(nombre_completo="Ana Pérez", run="11.111.111-1", tipo_nee=TipoNEE.TRANSITORIA.value)
    est_id = db.crear_estudiante(est)

    recuperado = db.obtener_estudiante(est_id)
    assert recuperado is not None
    assert recuperado.nombre_completo == "Ana Pérez"
    assert recuperado.run == "11.111.111-1"
    assert recuperado.tipo_nee == TipoNEE.TRANSITORIA.value


def test_obtener_estudiante_inexistente_devuelve_none(db):
    assert db.obtener_estudiante(9999) is None


def test_obtener_o_crear_estudiante_reutiliza_por_run(db):
    primero = db.obtener_o_crear_estudiante("Ana Pérez", run="22.222.222-2")
    segundo = db.obtener_o_crear_estudiante("Ana Pérez (nombre distinto)", run="22.222.222-2")
    assert primero.id == segundo.id  # No debe crear un duplicado.
    assert len(db.listar_estudiantes()) == 1


def test_actualizar_estudiante(db):
    est = Estudiante(nombre_completo="Pedro Soto")
    est.id = db.crear_estudiante(est)

    est.diagnostico_principal = "TEA"
    db.actualizar_estudiante(est)

    recuperado = db.obtener_estudiante(est.id)
    assert recuperado.diagnostico_principal == "TEA"


def test_eliminar_estudiante_elimina_en_cascada_sus_evaluaciones(db):
    est = Estudiante(nombre_completo="María Lara")
    est.id = db.crear_estudiante(est)
    ev = Evaluacion(estudiante_id=est.id, contenido="contenido de prueba")
    ev.id = db.crear_evaluacion(ev)

    db.eliminar_estudiante(est.id)

    assert db.obtener_estudiante(est.id) is None
    assert db.obtener_evaluacion(ev.id) is None  # ON DELETE CASCADE


# --------------------------------------------------------------------------- #
# Usuarios
# --------------------------------------------------------------------------- #

def test_crear_y_listar_usuarios(db):
    db.crear_usuario(Usuario(nombre_completo="Juan Soto", rol=RolUsuario.FONOAUDIOLOGO.value))
    db.crear_usuario(Usuario(nombre_completo="Carla Díaz", rol=RolUsuario.PSICOLOGO.value, activo=False))

    activos = db.listar_usuarios(solo_activos=True)
    todos = db.listar_usuarios(solo_activos=False)

    assert len(activos) == 1
    assert len(todos) == 2


def test_obtener_o_crear_usuario_reutiliza_por_nombre(db):
    u1 = db.obtener_o_crear_usuario("Juan Soto", rol=RolUsuario.FONOAUDIOLOGO.value)
    u2 = db.obtener_o_crear_usuario("juan soto", rol=RolUsuario.FONOAUDIOLOGO.value)  # distinto case
    assert u1.id == u2.id


# --------------------------------------------------------------------------- #
# Evaluaciones
# --------------------------------------------------------------------------- #

def test_crear_evaluacion_persiste_equipo_evaluador_como_lista(db):
    est_id = db.crear_estudiante(Estudiante(nombre_completo="Luis Vera"))
    ev = Evaluacion(
        estudiante_id=est_id,
        contenido="Informe de prueba",
        equipo_evaluador=[RolUsuario.PSICOLOGO.value, RolUsuario.EDUCADOR_DIFERENCIAL.value],
    )
    ev_id = db.crear_evaluacion(ev)

    recuperada = db.obtener_evaluacion(ev_id)
    assert recuperada.equipo_evaluador == [RolUsuario.PSICOLOGO.value, RolUsuario.EDUCADOR_DIFERENCIAL.value]


def test_listar_evaluaciones_por_estudiante_orden_descendente_por_fecha(db):
    est_id = db.crear_estudiante(Estudiante(nombre_completo="Sofía Ruiz"))
    db.crear_evaluacion(Evaluacion(estudiante_id=est_id, contenido="primera", fecha_evaluacion="2025-01-01"))
    db.crear_evaluacion(Evaluacion(estudiante_id=est_id, contenido="segunda", fecha_evaluacion="2026-01-01"))

    evaluaciones = db.listar_evaluaciones_por_estudiante(est_id)
    assert len(evaluaciones) == 2
    assert evaluaciones[0].contenido == "segunda"  # La más reciente primero.


def test_actualizar_ruta_pdf_cambia_estado_a_exportada(db):
    est_id = db.crear_estudiante(Estudiante(nombre_completo="Tomás Lira"))
    ev_id = db.crear_evaluacion(Evaluacion(estudiante_id=est_id, contenido="contenido"))

    db.actualizar_ruta_pdf(ev_id, "/tmp/informe.pdf")

    recuperada = db.obtener_evaluacion(ev_id)
    assert recuperada.estado == "exportada"
    assert recuperada.ruta_pdf_exportado == "/tmp/informe.pdf"


def test_evaluacion_con_estudiante_inexistente_falla_por_fk(db):
    """Las claves foraneas estan activas: no se puede crear una evaluacion
    para un estudiante que no existe."""
    ev = Evaluacion(estudiante_id=99999, contenido="orfana")
    with pytest.raises(DatabaseError):
        db.crear_evaluacion(ev)


def test_inyeccion_sql_no_rompe_la_busqueda(db):
    """Las consultas parametrizadas deben tratar la entrada como dato, no como SQL."""
    db.crear_estudiante(Estudiante(nombre_completo="Estudiante Normal"))
    intento_inyeccion = "'; DROP TABLE estudiantes; --"
    resultado = db.buscar_estudiantes_por_nombre(intento_inyeccion)
    assert resultado == []
    # La tabla debe seguir existiendo y con su registro intacto.
    assert len(db.listar_estudiantes()) == 1

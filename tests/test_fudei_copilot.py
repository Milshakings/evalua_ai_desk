"""
Pruebas automatizadas (pytest) para src/services/fudei_copilot.py.

Ejecutar con:  pytest tests/test_fudei_copilot.py -v
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.database.models import Estudiante, Usuario, Evaluacion, RolUsuario, TipoNEE
from src.services.fudei_copilot import (
    construir_paquete_fudei,
    generar_texto_portapapeles,
    exportar_json,
    _PLACEHOLDER,
)


def _datos_de_ejemplo():
    estudiante = Estudiante(
        nombre_completo="Ana Pérez",
        run="12.345.678-9",
        curso_actual="4° Básico A",
        region="Metropolitana",
        comuna="Maipú",
        establecimiento="Liceo Demo",
        diagnostico_principal="Trastorno del Lenguaje",
        tipo_nee=TipoNEE.TRANSITORIA.value,
    )
    profesional = Usuario(
        nombre_completo="Juan Soto",
        rol=RolUsuario.FONOAUDIOLOGO.value,
        profesion="Fonoaudiólogo",
        correo="juan.soto@liceo.cl",
        telefono="+56 9 1234 5678",
    )
    evaluacion = Evaluacion(
        estudiante_id=1,
        id=42,
        contenido=(
            "Anamnesis: antecedentes de retraso en lenguaje expresivo.\n"
            "Recomendaciones: plan de apoyo fonoaudiológico semanal.\n"
            "Observaciones: buena disposición familiar."
        ),
        fecha_consentimiento_familia="2026-01-10",
        fecha_proxima_revaluacion="2027-06-01",
        equipo_evaluador=[RolUsuario.FONOAUDIOLOGO.value],
    )
    return estudiante, evaluacion, profesional


def test_construir_paquete_usa_los_datos_reales_del_estudiante():
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)

    assert paquete.estudiante_establecimiento.nombre == "Ana Pérez"
    assert paquete.estudiante_establecimiento.run == "12.345.678-9"
    assert paquete.diagnostico_equipo_evaluador.tipo_nee == TipoNEE.TRANSITORIA.value
    assert paquete.diagnostico_equipo_evaluador.diagnostico == "Trastorno del Lenguaje"
    assert paquete.evaluacion_id == 42


def test_campos_no_capturados_quedan_marcados_como_pendientes():
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)

    # La app aun no captura el detalle fino de cada ambito (salvo curricular,
    # que se infiere de las recomendaciones): deben quedar como pendientes,
    # nunca inventados/vacios silenciosamente.
    assert paquete.identificacion_nee.ambito_cognitivo == _PLACEHOLDER
    assert paquete.identificacion_nee.ambito_psicomotor == _PLACEHOLDER
    assert _PLACEHOLDER not in paquete.identificacion_nee.ambito_curricular


def test_ambito_curricular_se_completa_desde_las_recomendaciones_del_informe():
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)
    assert "apoyo fonoaudiológico" in paquete.identificacion_nee.ambito_curricular.lower()


def test_texto_portapapeles_incluye_las_cinco_pestanas_del_fudei():
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)
    texto = generar_texto_portapapeles(paquete)

    for pestana in (
        "ESTUDIANTE Y ESTABLECIMIENTO",
        "DIAGNÓSTICO Y EQUIPO EVALUADOR",
        "ANTECEDENTES EVALUACIÓN INTEGRAL",
        "IDENTIFICACIÓN DE NEE",
        "CIERRE",
    ):
        assert pestana in texto

    assert "Ana Pérez" in texto
    assert "Juan Soto" in texto


def test_exportar_json_genera_archivo_valido_y_completo(tmp_path):
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)

    ruta = tmp_path / "fudei.json"
    assert exportar_json(paquete, str(ruta)) is True
    assert ruta.exists()

    contenido = json.loads(ruta.read_text(encoding="utf-8"))
    assert contenido["estudiante_establecimiento"]["nombre"] == "Ana Pérez"
    assert contenido["evaluacion_id"] == 42


def test_exportar_json_en_ruta_invalida_devuelve_false():
    estudiante, evaluacion, profesional = _datos_de_ejemplo()
    paquete = construir_paquete_fudei(estudiante, evaluacion, profesional)
    # Ruta con un caracter nulo: invalida en cualquier sistema de archivos.
    assert exportar_json(paquete, "/ruta/invalida/\x00archivo.json") is False

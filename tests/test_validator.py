"""
Pruebas automatizadas (pytest) para src/utils/validator.py.

Ejecutar con:  pytest tests/test_validator.py -v
"""

import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.database.models import Evaluacion, Estudiante, Usuario, RolUsuario
from src.utils.validator import Decreto170Validator


def _evaluacion_completa(**overrides) -> Evaluacion:
    base = dict(
        estudiante_id=1,
        contenido=(
            "Antecedentes (Anamnesis): la estudiante presenta antecedentes relevantes. "
            "Diagnóstico: Trastorno del Lenguaje (NEET). "
            "Recomendaciones: plan de apoyo fonoaudiológico."
        ),
        fecha_consentimiento_familia=date.today().isoformat(),
        fecha_proxima_revaluacion=(date.today() + timedelta(days=365)).isoformat(),
        equipo_evaluador=[RolUsuario.FONOAUDIOLOGO.value],
    )
    base.update(overrides)
    return Evaluacion(**base)


def test_informe_completo_es_valido():
    estudiante = Estudiante(nombre_completo="Ana Pérez", diagnostico_principal="Trastorno del Lenguaje")
    profesional = Usuario(nombre_completo="Juan Soto", rol=RolUsuario.FONOAUDIOLOGO.value)

    resultado = Decreto170Validator().validar(_evaluacion_completa(), estudiante, [profesional])

    assert resultado.es_valido
    assert resultado.errores == []


def test_informe_vacio_es_invalido():
    resultado = Decreto170Validator().validar(_evaluacion_completa(contenido=""))
    assert not resultado.es_valido
    assert any("vacio" in e.lower() for e in resultado.errores)


def test_falta_diagnostico_en_texto_y_ficha_es_error():
    contenido_sin_diagnostico = "Recomendaciones: se sugiere apoyo en aula."
    resultado = Decreto170Validator().validar(_evaluacion_completa(contenido=contenido_sin_diagnostico))
    assert not resultado.es_valido
    assert any("diagnostico" in e.lower() for e in resultado.errores)


def test_diagnostico_en_ficha_pero_no_en_texto_genera_advertencia_no_error():
    estudiante = Estudiante(nombre_completo="Ana Pérez", diagnostico_principal="TEA")
    contenido_sin_diagnostico = "Recomendaciones: se sugiere apoyo en aula y plan de trabajo."
    resultado = Decreto170Validator().validar(
        _evaluacion_completa(contenido=contenido_sin_diagnostico), estudiante
    )
    assert resultado.es_valido  # No es error bloqueante.
    assert any("ficha del estudiante" in a.lower() for a in resultado.advertencias)


def test_sin_equipo_evaluador_es_error():
    resultado = Decreto170Validator().validar(_evaluacion_completa(equipo_evaluador=[]))
    assert not resultado.es_valido
    assert any("equipo evaluador" in e.lower() for e in resultado.errores)


def test_fecha_evaluacion_en_el_futuro_es_error():
    fecha_futura = (date.today() + timedelta(days=10)).isoformat()
    resultado = Decreto170Validator().validar(_evaluacion_completa(fecha_evaluacion=fecha_futura))
    assert not resultado.es_valido
    assert any("futuro" in e.lower() for e in resultado.errores)


def test_fecha_proxima_revaluacion_vencida_es_error():
    fecha_vencida = (date.today() - timedelta(days=10)).isoformat()
    resultado = Decreto170Validator().validar(_evaluacion_completa(fecha_proxima_revaluacion=fecha_vencida))
    assert not resultado.es_valido
    assert any("vencer" in e.lower() or "vigencia" in e.lower() or "venció" in e.lower() for e in resultado.errores)


def test_sin_fecha_consentimiento_familia_es_advertencia():
    resultado = Decreto170Validator().validar(_evaluacion_completa(fecha_consentimiento_familia=None))
    assert any("consentimiento" in a.lower() for a in resultado.advertencias)


def test_profesional_no_idoneo_para_diagnostico_genera_advertencia():
    estudiante = Estudiante(nombre_completo="Ana Pérez", diagnostico_principal="Trastorno del Lenguaje")
    # Un Director/a no es un rol clínico tipicamente idoneo para este diagnostico.
    profesional = Usuario(nombre_completo="Director Demo", rol=RolUsuario.DIRECTOR.value)
    resultado = Decreto170Validator().validar(_evaluacion_completa(), estudiante, [profesional])
    assert any("idoneo" in a.lower() for a in resultado.advertencias)

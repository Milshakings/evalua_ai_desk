"""
Validador de cumplimiento normativo (Decreto 170 / FUDEI) para EvaluaLite.

Este modulo NO sustituye una revision legal/tecnica humana. Implementa una
"primera pasada" automatica, configurable, que detecta omisiones evidentes
en un informe antes de exportarlo o enviarlo al equipo de Programa de
Integracion Escolar (PIE): presencia de diagnostico, idoneidad declarada del
equipo evaluador, y vigencia de fechas clave.

Las reglas exactas (palabras clave, plazos en meses, roles validos) son
deliberadamente explicitas y editables en `ReglasDecreto170`, en vez de estar
"quemadas" dentro de la logica de validacion: el equipo del proyecto puede
ajustarlas sin tocar el motor de validacion si la normativa o sus criterios
internos cambian.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import List, Optional

from src.database.models import Evaluacion, Estudiante, Usuario, RolUsuario
from src.utils.logger import get_logger

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Resultado de validacion
# --------------------------------------------------------------------------- #

@dataclass
class ValidationResult:
    """
    Resultado de una validacion.

    - `errores`: incumplimientos que deberian bloquear la exportacion/envio.
    - `advertencias`: observaciones que conviene revisar, pero no son bloqueantes.
    """
    errores: List[str] = field(default_factory=list)
    advertencias: List[str] = field(default_factory=list)

    @property
    def es_valido(self) -> bool:
        """Cumple los requisitos minimos si no hay errores (las advertencias no bloquean)."""
        return len(self.errores) == 0

    def resumen(self) -> str:
        partes = []
        if self.es_valido:
            partes.append("✅ El informe cumple los requisitos minimos verificados.")
        else:
            partes.append(f"❌ Se encontraron {len(self.errores)} incumplimiento(s):")
            partes.extend(f"  - {e}" for e in self.errores)
        if self.advertencias:
            partes.append(f"⚠️ Advertencias ({len(self.advertencias)}):")
            partes.extend(f"  - {a}" for a in self.advertencias)
        return "\n".join(partes)


# --------------------------------------------------------------------------- #
# Reglas configurables
# --------------------------------------------------------------------------- #

@dataclass
class ReglasDecreto170:
    """Parametros editables de la validacion. Ajustar aqui, no en la logica."""

    # Palabras/frases clave cuya presencia (en cualquier variante de
    # mayusculas/minusculas) se interpreta como evidencia de que la seccion
    # correspondiente del informe fue desarrollada.
    palabras_clave_diagnostico: tuple = (
        "diagnóstico", "diagnostico", "nee", "neet", "neep",
    )
    palabras_clave_anamnesis: tuple = ("anamnesis", "antecedentes")
    palabras_clave_recomendaciones: tuple = (
        "recomendación", "recomendaciones", "plan de intervención",
        "sugerencias", "apoyos",
    )

    # Roles que se consideran parte valida de un "equipo evaluador" para
    # efectos de Evaluacion Diagnostica Integral e Interdisciplinaria.
    roles_equipo_evaluador_validos: tuple = tuple(r.value for r in RolUsuario if r != RolUsuario.OTRO)

    # Cantidad minima de profesionales distintos que se espera ver
    # involucrados en una evaluacion integral (ademas de quien la redacta).
    minimo_integrantes_equipo: int = 1

    # Vigencia de fechas: una evaluacion de NEE Transitoria (NEET) suele
    # requerir revaluacion periodica; se marca como "vencida" si la fecha de
    # proxima revaluacion ya pasó. Este valor es una aproximacion razonable
    # y debe confirmarse/ajustarse junto al equipo PIE/normativo del colegio.
    meses_vigencia_diagnostico_neet: int = 24

    def __post_init__(self):
        # Sanea el valor anterior si quedo mal formado por edicion manual.
        if not isinstance(self.meses_vigencia_diagnostico_neet, int):
            self.meses_vigencia_diagnostico_neet = 24


# --------------------------------------------------------------------------- #
# Validador principal
# --------------------------------------------------------------------------- #

class Decreto170Validator:
    """
    Valida un informe (Evaluacion) frente a un conjunto de requisitos
    minimos asociados al Decreto 170 / proceso FUDEI.

    Ejemplo:
        validador = Decreto170Validator()
        resultado = validador.validar(evaluacion, estudiante, equipo_usuarios)
        if not resultado.es_valido:
            print(resultado.resumen())
    """

    def __init__(self, reglas: Optional[ReglasDecreto170] = None):
        self.reglas = reglas or ReglasDecreto170()

    # ------------------------------------------------------------------ #
    # API publica
    # ------------------------------------------------------------------ #

    def validar(
        self,
        evaluacion: Evaluacion,
        estudiante: Optional[Estudiante] = None,
        equipo_evaluador: Optional[List[Usuario]] = None,
    ) -> ValidationResult:
        """
        Ejecuta todas las validaciones disponibles sobre una evaluacion.

        Args:
            evaluacion: la Evaluacion (informe) a validar. Su `.contenido`
                es el texto completo generado/editado en la app.
            estudiante: el Estudiante asociado, si esta disponible (permite
                validar coherencia de diagnostico/tipo de NEE).
            equipo_evaluador: lista de Usuario que participaron en la
                evaluacion (permite validar idoneidad del equipo).
        """
        resultado = ValidationResult()

        self._validar_contenido_minimo(evaluacion, resultado)
        self._validar_diagnostico(evaluacion, estudiante, resultado)
        self._validar_equipo_evaluador(evaluacion, equipo_evaluador, estudiante, resultado)
        self._validar_fechas(evaluacion, resultado)

        logger.info(
            f"Validacion Decreto 170 para evaluacion id={evaluacion.id}: "
            f"{'OK' if resultado.es_valido else 'CON ERRORES'} "
            f"({len(resultado.errores)} errores, {len(resultado.advertencias)} advertencias)"
        )
        return resultado

    # ------------------------------------------------------------------ #
    # Reglas individuales
    # ------------------------------------------------------------------ #

    def _contiene_alguna(self, texto: str, palabras_clave: tuple) -> bool:
        texto_normalizado = (texto or "").lower()
        return any(palabra in texto_normalizado for palabra in palabras_clave)

    def _validar_contenido_minimo(self, evaluacion: Evaluacion, resultado: ValidationResult) -> None:
        contenido = (evaluacion.contenido or "").strip()
        if not contenido:
            resultado.errores.append("El informe no tiene contenido (esta vacio).")
            return
        if len(contenido) < 100:
            resultado.advertencias.append(
                "El contenido del informe es muy breve (<100 caracteres); "
                "revisar si esta completo."
            )

        if not self._contiene_alguna(contenido, self.reglas.palabras_clave_anamnesis):
            resultado.advertencias.append(
                "No se detectaron antecedentes/anamnesis explicitos en el informe."
            )
        if not self._contiene_alguna(contenido, self.reglas.palabras_clave_recomendaciones):
            resultado.advertencias.append(
                "No se detectaron recomendaciones o plan de apoyo explicitos en el informe."
            )

    def _validar_diagnostico(
        self,
        evaluacion: Evaluacion,
        estudiante: Optional[Estudiante],
        resultado: ValidationResult,
    ) -> None:
        """El Decreto 170 exige que toda evaluacion identifique un diagnostico/NEE."""
        contenido = evaluacion.contenido or ""
        tiene_diagnostico_en_texto = self._contiene_alguna(
            contenido, self.reglas.palabras_clave_diagnostico
        )
        tiene_diagnostico_en_ficha = bool(
            estudiante and (estudiante.diagnostico_principal or "").strip()
        )

        if not tiene_diagnostico_en_texto and not tiene_diagnostico_en_ficha:
            resultado.errores.append(
                "No se identifico un diagnostico / tipo de NEE, ni en el contenido "
                "del informe ni en la ficha del estudiante. El Decreto 170 exige "
                "que toda evaluacion declare un diagnostico o NEE asociado."
            )
        elif not tiene_diagnostico_en_texto:
            resultado.advertencias.append(
                "El diagnostico esta registrado en la ficha del estudiante, pero no "
                "se menciona explicitamente dentro del texto del informe."
            )

    def _validar_equipo_evaluador(
        self,
        evaluacion: Evaluacion,
        equipo_evaluador: Optional[List[Usuario]],
        estudiante: Optional[Estudiante],
        resultado: ValidationResult,
    ) -> None:
        """
        Valida que exista un equipo evaluador declarado y que sus roles sean
        coherentes con un proceso de Evaluacion Diagnostica Integral e
        Interdisciplinaria (idealmente mas de una disciplina involucrada).
        """
        equipo_evaluador = equipo_evaluador or []
        nombres_en_modelo = evaluacion.equipo_evaluador or []

        if not equipo_evaluador and not nombres_en_modelo:
            resultado.errores.append(
                "No hay equipo evaluador registrado para esta evaluacion. "
                "El Decreto 170 exige un proceso interdisciplinario con al menos "
                "un/a profesional idoneo/a identificado/a."
            )
            return

        if len(equipo_evaluador) < self.reglas.minimo_integrantes_equipo:
            resultado.advertencias.append(
                f"Se esperaba al menos {self.reglas.minimo_integrantes_equipo} "
                f"profesional(es) en el equipo evaluador; hay {len(equipo_evaluador)} registrado(s)."
            )

        roles_invalidos = [
            u.nombre_completo for u in equipo_evaluador
            if u.rol not in self.reglas.roles_equipo_evaluador_validos
            and u.rol != RolUsuario.OTRO.value
        ]
        if roles_invalidos:
            resultado.advertencias.append(
                f"Profesional(es) con rol no reconocido en el equipo evaluador: {', '.join(roles_invalidos)}."
            )

        diagnostico = (estudiante.diagnostico_principal if estudiante else "") or ""
        if diagnostico and equipo_evaluador:
            alguien_idoneo = any(u.es_idoneo_para(diagnostico) for u in equipo_evaluador)
            if not alguien_idoneo:
                resultado.advertencias.append(
                    "Ningun integrante del equipo evaluador parece tener un rol "
                    f"tipicamente idoneo para el diagnostico '{diagnostico}'. "
                    "Revisar si falta incorporar a un/a especialista pertinente."
                )

    def _validar_fechas(self, evaluacion: Evaluacion, resultado: ValidationResult) -> None:
        """Valida que las fechas declaradas sean coherentes y, si corresponde, vigentes."""
        hoy = date.today()

        fecha_evaluacion = self._parsear_fecha(evaluacion.fecha_evaluacion)
        if fecha_evaluacion is None:
            resultado.errores.append(
                f"La fecha de evaluacion ('{evaluacion.fecha_evaluacion}') no es una fecha valida (formato esperado: YYYY-MM-DD)."
            )
        elif fecha_evaluacion > hoy:
            resultado.errores.append("La fecha de evaluacion esta en el futuro.")

        if evaluacion.fecha_consentimiento_familia:
            fecha_consentimiento = self._parsear_fecha(evaluacion.fecha_consentimiento_familia)
            if fecha_consentimiento is None:
                resultado.advertencias.append(
                    "La fecha de consentimiento informado de la familia no es valida."
                )
            elif fecha_evaluacion and fecha_consentimiento > fecha_evaluacion:
                resultado.advertencias.append(
                    "El consentimiento de la familia esta fechado despues de la evaluacion; "
                    "verificar el orden cronologico (normalmente el consentimiento debe ser previo)."
                )
        else:
            resultado.advertencias.append(
                "No se registro la fecha de consentimiento informado de la familia."
            )

        if evaluacion.fecha_proxima_revaluacion:
            fecha_revaluacion = self._parsear_fecha(evaluacion.fecha_proxima_revaluacion)
            if fecha_revaluacion and fecha_revaluacion < hoy:
                resultado.errores.append(
                    f"La fecha de proxima revaluacion ({evaluacion.fecha_proxima_revaluacion}) "
                    "ya venció. Este informe deberia actualizarse antes de usarse."
                )
        elif fecha_evaluacion:
            # Si no hay fecha de revaluacion explicita, advertir usando el plazo configurado
            # (relevante sobre todo para NEE Transitoria).
            vencimiento_estimado = fecha_evaluacion + timedelta(
                days=30 * self.reglas.meses_vigencia_diagnostico_neet
            )
            if vencimiento_estimado < hoy:
                resultado.advertencias.append(
                    "No hay fecha de proxima revaluacion registrada, y han pasado mas de "
                    f"{self.reglas.meses_vigencia_diagnostico_neet} meses desde la evaluacion. "
                    "Si corresponde a NEE Transitoria, probablemente requiera revaluacion."
                )

    @staticmethod
    def _parsear_fecha(valor: Optional[str]) -> Optional[date]:
        if not valor:
            return None
        try:
            return datetime.strptime(valor, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None

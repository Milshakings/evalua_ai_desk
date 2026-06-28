"""
Modo Copiloto FUDEI.

Contexto del problema: el Formulario Único de Evaluación Integral (FUDEI)
solo puede completarse manualmente en el portal en línea del Ministerio de
Educación; no existe una API ministerial publica contra la cual EvaluaLite
pueda integrarse para enviar los datos automaticamente.

Solucion pragmatica implementada aqui (el "Copiloto"):

  1. Construye, a partir de los datos ya disponibles en EvaluaLite
     (Estudiante, Evaluacion, equipo evaluador), un paquete de datos
     estructurado (`PaqueteFUDEI`) que respeta las mismas "pestañas" y
     campos del formulario oficial.
  2. Genera una version en TEXTO, organizada pestaña por pestaña, lista
     para copiar y pegar directamente en el formulario web del FUDEI
     (`generar_texto_portapapeles` + `copiar_al_portapapeles`).
  3. Exporta el mismo paquete como JSON (`exportar_json`), dejando una
     puerta de entrada lista para el dia en que exista (o se construya
     internamente) una API/automatizacion real: bastaria con reemplazar el
     "consumidor" del JSON (hoy: un archivo en disco) por una llamada HTTP
     o un script de automatizacion de navegador (p.ej. Selenium/Playwright),
     sin tocar la logica de construccion de datos.

La estructura de pestañas y campos esta basada en el formulario oficial
"Formulario Único de Evaluación Integral, FUDEI" (version PDF de referencia
incluida en este repositorio, carpeta `fudei2024/`).
"""

from __future__ import annotations

import json
import tkinter as tk
from dataclasses import dataclass, field, asdict
from datetime import date
from pathlib import Path
from typing import Optional, List

from src.database.models import Estudiante, Evaluacion, Usuario
from src.utils.logger import get_logger

logger = get_logger(__name__)

_PLACEHOLDER = "PENDIENTE: completar manualmente en el portal FUDEI"


# --------------------------------------------------------------------------- #
# Estructura del paquete (refleja las pestañas reales del FUDEI)
# --------------------------------------------------------------------------- #

@dataclass
class _PestanaEstudianteEstablecimiento:
    nombre: str
    run: Optional[str]
    fecha_nacimiento: Optional[str]
    curso_actual: Optional[str]
    region: Optional[str]
    comuna: Optional[str]
    nombre_establecimiento: Optional[str]
    lengua_habitual_es_espanol: bool = True
    lengua_alternativa: Optional[str] = None


@dataclass
class _PestanaDiagnosticoEquipoEvaluador:
    tipo_nee: str                                   # "NEET" | "NEEP" | "Sin definir"
    diagnostico: Optional[str]
    fecha_emision_diagnostico: Optional[str]
    fecha_consentimiento_familia: Optional[str]
    fecha_proxima_revaluacion: Optional[str]
    sindrome_asociado: str = "Ninguno"


@dataclass
class _PestanaAntecedentesEvaluacionIntegral:
    anamnesis: str
    valoracion_salud: str
    evaluacion_psicoeducativa: str
    contexto_familiar_favorece: str
    contexto_familiar_dificulta: str
    contexto_escolar_favorece: str
    contexto_escolar_dificulta: str
    observaciones: str


@dataclass
class _PestanaIdentificacionNEE:
    """
    Ámbitos del FUDEI. El Ámbito Curricular es obligatorio segun el
    formulario oficial; el resto se marca solo si la o el estudiante
    requiere apoyo en ese ámbito especifico.
    """
    ambito_cognitivo: str = _PLACEHOLDER
    ambito_lenguaje: str = _PLACEHOLDER
    ambito_comunicacion: str = _PLACEHOLDER
    ambito_sensoperceptivo: str = _PLACEHOLDER
    ambito_psicomotor: str = _PLACEHOLDER
    ambito_afectivo_social: str = _PLACEHOLDER
    ambito_emocional: str = _PLACEHOLDER
    ambito_curricular: str = _PLACEHOLDER  # Obligatorio: siempre debe completarse.
    ambito_familiar: str = _PLACEHOLDER
    otro_ambito: Optional[str] = None
    fortalezas_personales: Optional[str] = None
    profesionales_requeridos: List[str] = field(default_factory=list)
    requiere_adecuaciones_objetivos_aprendizaje: Optional[bool] = None


@dataclass
class _PestanaCierre:
    profesional_responsable_nombre: str
    profesional_responsable_profesion: str
    profesional_responsable_cargo: Optional[str]
    profesional_responsable_telefono: Optional[str]
    profesional_responsable_correo: Optional[str]
    director_nombre: Optional[str] = _PLACEHOLDER
    director_telefono: Optional[str] = None
    director_correo: Optional[str] = None


@dataclass
class PaqueteFUDEI:
    """Paquete completo, listo para copiar/pegar o exportar como JSON."""
    generado_en: str
    evaluacion_id: Optional[int]
    estudiante_establecimiento: _PestanaEstudianteEstablecimiento
    diagnostico_equipo_evaluador: _PestanaDiagnosticoEquipoEvaluador
    antecedentes_evaluacion_integral: _PestanaAntecedentesEvaluacionIntegral
    identificacion_nee: _PestanaIdentificacionNEE
    cierre: _PestanaCierre

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Construcción del paquete a partir de los datos de EvaluaLite
# --------------------------------------------------------------------------- #

def construir_paquete_fudei(
    estudiante: Estudiante,
    evaluacion: Evaluacion,
    profesional_responsable: Usuario,
    director_nombre: Optional[str] = None,
    director_telefono: Optional[str] = None,
    director_correo: Optional[str] = None,
) -> PaqueteFUDEI:
    """
    Construye un PaqueteFUDEI a partir de los modelos ya persistidos en
    EvaluaLite. Los campos que la app aun no captura de forma estructurada
    (p.ej. el detalle fino de cada ámbito de evaluación) quedan marcados
    con un placeholder explícito, para que quien complete el FUDEI en el
    portal oficial sepa exactamente qué falta por revisar y no asuma que
    ya está resuelto.
    """
    contenido = evaluacion.contenido or ""

    estudiante_establecimiento = _PestanaEstudianteEstablecimiento(
        nombre=estudiante.nombre_completo,
        run=estudiante.run,
        fecha_nacimiento=estudiante.fecha_nacimiento,
        curso_actual=estudiante.curso_actual,
        region=estudiante.region,
        comuna=estudiante.comuna,
        nombre_establecimiento=estudiante.establecimiento,
    )

    diagnostico_equipo = _PestanaDiagnosticoEquipoEvaluador(
        tipo_nee=estudiante.tipo_nee,
        diagnostico=estudiante.diagnostico_principal,
        fecha_emision_diagnostico=None,  # No capturado aun por la app; completar manualmente.
        fecha_consentimiento_familia=evaluacion.fecha_consentimiento_familia,
        fecha_proxima_revaluacion=evaluacion.fecha_proxima_revaluacion,
    )

    antecedentes = _PestanaAntecedentesEvaluacionIntegral(
        anamnesis=_extraer_seccion(contenido, ["anamnesis", "antecedentes"]) or _PLACEHOLDER,
        valoracion_salud=_extraer_seccion(contenido, ["salud"]) or _PLACEHOLDER,
        evaluacion_psicoeducativa=_extraer_seccion(contenido, ["psicoeducativa", "evaluación psico"]) or _PLACEHOLDER,
        contexto_familiar_favorece=_PLACEHOLDER,
        contexto_familiar_dificulta=_PLACEHOLDER,
        contexto_escolar_favorece=_PLACEHOLDER,
        contexto_escolar_dificulta=_PLACEHOLDER,
        observaciones=_extraer_seccion(contenido, ["observaciones"]) or "",
    )

    identificacion_nee = _PestanaIdentificacionNEE(
        ambito_curricular=_extraer_seccion(contenido, ["curricular", "recomendaciones", "plan de intervención"]) or _PLACEHOLDER,
        profesionales_requeridos=list(dict.fromkeys(evaluacion.equipo_evaluador or [profesional_responsable.rol])),
    )

    cierre = _PestanaCierre(
        profesional_responsable_nombre=profesional_responsable.nombre_completo,
        profesional_responsable_profesion=profesional_responsable.profesion or profesional_responsable.rol,
        profesional_responsable_cargo=profesional_responsable.rol,
        profesional_responsable_telefono=profesional_responsable.telefono,
        profesional_responsable_correo=profesional_responsable.correo,
        director_nombre=director_nombre or _PLACEHOLDER,
        director_telefono=director_telefono,
        director_correo=director_correo,
    )

    return PaqueteFUDEI(
        generado_en=date.today().isoformat(),
        evaluacion_id=evaluacion.id,
        estudiante_establecimiento=estudiante_establecimiento,
        diagnostico_equipo_evaluador=diagnostico_equipo,
        antecedentes_evaluacion_integral=antecedentes,
        identificacion_nee=identificacion_nee,
        cierre=cierre,
    )


def _extraer_seccion(texto: str, palabras_clave: List[str], max_chars: int = 600) -> Optional[str]:
    """
    Heurística simple: busca un párrafo del informe que contenga alguna de
    las `palabras_clave` y lo devuelve (recortado). No es NLP real: es un
    "mejor esfuerzo" para pre-rellenar el copiloto y ahorrar tipeo; el
    contenido sugerido siempre debe revisarse antes de pegarlo en el FUDEI.
    """
    if not texto:
        return None
    parrafos = [p.strip() for p in texto.split("\n") if p.strip()]
    texto_lower_palabras = [p.lower() for p in palabras_clave]
    for parrafo in parrafos:
        parrafo_lower = parrafo.lower()
        if any(palabra in parrafo_lower for palabra in texto_lower_palabras):
            return parrafo[:max_chars]
    return None


# --------------------------------------------------------------------------- #
# Salida 1: texto formateado para copiar y pegar en el portal FUDEI
# --------------------------------------------------------------------------- #

def generar_texto_portapapeles(paquete: PaqueteFUDEI) -> str:
    """Genera el texto pestaña-por-pestaña, en el mismo orden del FUDEI oficial."""
    ee = paquete.estudiante_establecimiento
    dx = paquete.diagnostico_equipo_evaluador
    ant = paquete.antecedentes_evaluacion_integral
    nee = paquete.identificacion_nee
    cierre = paquete.cierre

    bloques = [
        "===== PESTAÑA: ESTUDIANTE Y ESTABLECIMIENTO =====",
        f"Nombre: {ee.nombre}",
        f"RUN: {ee.run or _PLACEHOLDER}",
        f"Fecha de nacimiento: {ee.fecha_nacimiento or _PLACEHOLDER}",
        f"Curso actual: {ee.curso_actual or _PLACEHOLDER}",
        f"Región: {ee.region or _PLACEHOLDER}    Comuna: {ee.comuna or _PLACEHOLDER}",
        f"Establecimiento: {ee.nombre_establecimiento or _PLACEHOLDER}",
        "",
        "===== PESTAÑA: DIAGNÓSTICO Y EQUIPO EVALUADOR =====",
        f"NEE: {dx.tipo_nee}",
        f"Diagnóstico: {dx.diagnostico or _PLACEHOLDER}",
        f"Fecha de emisión del diagnóstico: {dx.fecha_emision_diagnostico or _PLACEHOLDER}",
        f"Fecha consentimiento familia: {dx.fecha_consentimiento_familia or _PLACEHOLDER}",
        f"Fecha próxima revaluación: {dx.fecha_proxima_revaluacion or 'No aplica / No registrada'}",
        f"Síndrome asociado: {dx.sindrome_asociado}",
        "",
        "===== PESTAÑA: ANTECEDENTES EVALUACIÓN INTEGRAL =====",
        f"Anamnesis: {ant.anamnesis}",
        f"Valoración de Salud: {ant.valoracion_salud}",
        f"Evaluación Psico-educativa: {ant.evaluacion_psicoeducativa}",
        f"Contexto Familiar (favorece): {ant.contexto_familiar_favorece}",
        f"Contexto Familiar (dificulta): {ant.contexto_familiar_dificulta}",
        f"Contexto Escolar (favorece): {ant.contexto_escolar_favorece}",
        f"Contexto Escolar (dificulta): {ant.contexto_escolar_dificulta}",
        f"Observaciones: {ant.observaciones or '(sin observaciones adicionales)'}",
        "",
        "===== PESTAÑA: IDENTIFICACIÓN DE NEE (ámbitos) =====",
        f"Ámbito Cognitivo: {nee.ambito_cognitivo}",
        f"Ámbito del Lenguaje: {nee.ambito_lenguaje}",
        f"Ámbito de la Comunicación: {nee.ambito_comunicacion}",
        f"Ámbito Sensoperceptivo: {nee.ambito_sensoperceptivo}",
        f"Ámbito Psicomotor: {nee.ambito_psicomotor}",
        f"Ámbito Afectivo y Social: {nee.ambito_afectivo_social}",
        f"Ámbito Emocional: {nee.ambito_emocional}",
        f"Ámbito Curricular (obligatorio): {nee.ambito_curricular}",
        f"Ámbito Familiar: {nee.ambito_familiar}",
        f"Otro Ámbito: {nee.otro_ambito or '(no aplica)'}",
        f"Fortalezas personales: {nee.fortalezas_personales or _PLACEHOLDER}",
        f"Profesionales requeridos: {', '.join(nee.profesionales_requeridos) or _PLACEHOLDER}",
        "",
        "===== PESTAÑA: CIERRE =====",
        f"Profesional Responsable: {cierre.profesional_responsable_nombre} "
        f"({cierre.profesional_responsable_profesion})",
        f"Cargo: {cierre.profesional_responsable_cargo or _PLACEHOLDER}    "
        f"Teléfono: {cierre.profesional_responsable_telefono or _PLACEHOLDER}",
        f"Correo: {cierre.profesional_responsable_correo or _PLACEHOLDER}",
        f"Director/a del Establecimiento: {cierre.director_nombre}",
        f"Teléfono director/a: {cierre.director_telefono or _PLACEHOLDER}    "
        f"Correo director/a: {cierre.director_correo or _PLACEHOLDER}",
        "",
        f"(Generado por EvaluaLite — Modo Copiloto FUDEI — {paquete.generado_en})",
        "NOTA: Revisa cada campo marcado como "
        f"'{_PLACEHOLDER}' antes de finalizar el proceso en el portal oficial.",
    ]
    return "\n".join(bloques)


def copiar_al_portapapeles(texto: str) -> bool:
    """
    Copia `texto` al portapapeles del sistema, reutilizando el mismo patrón
    de 'root de Tkinter oculto' que ya usa `src/utils/file_handler.py`.
    Devuelve True si la copia fue exitosa.
    """
    try:
        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(texto)
        root.update()  # Necesario en algunos sistemas para que el portapapeles persista.
        root.destroy()
        return True
    except Exception as e:
        logger.error(f"No se pudo copiar al portapapeles: {e}")
        return False


# --------------------------------------------------------------------------- #
# Salida 2: JSON estructurado (punto de extensión para una futura API/RPA)
# --------------------------------------------------------------------------- #

def exportar_json(paquete: PaqueteFUDEI, ruta_salida: str) -> bool:
    """
    Exporta el paquete como JSON a disco. Pensado como punto de extensión:
    el mismo `paquete.to_dict()` que se vuelca aquí a un archivo podría, en
    el futuro, enviarse a una API ministerial (si llega a existir) o
    alimentar un script de automatización de navegador (Selenium/Playwright)
    que complete el formulario web del FUDEI sin intervención manual.
    """
    try:
        Path(ruta_salida).parent.mkdir(parents=True, exist_ok=True)
        with open(ruta_salida, "w", encoding="utf-8") as f:
            json.dump(paquete.to_dict(), f, ensure_ascii=False, indent=2)
        logger.info(f"Paquete FUDEI exportado a JSON: {ruta_salida}")
        return True
    except (OSError, ValueError) as e:
        logger.error(f"Error al exportar el paquete FUDEI a JSON: {e}")
        return False

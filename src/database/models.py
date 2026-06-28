"""
Modelos de datos para EvaluaLite.

Implementa un "ORM personalizado" ligero (dataclasses + helpers de
serializacion), tal como se describe en TECHNOLOGIES.md. No depende de
SQLAlchemy ni de otro ORM externo: db_manager.py se encarga de traducir
estas estructuras a filas de SQLite y viceversa.

Diseno:
- Cada modelo tiene un `id: Optional[int] = None` (None antes de persistir).
- `from_row()` construye una instancia a partir de un sqlite3.Row.
- `to_dict()` devuelve una representacion serializable (para JSON, logs, etc.).
- Las fechas se almacenan como strings ISO-8601 (YYYY-MM-DD) para simplificar
  comparaciones y evitar problemas de zona horaria en SQLite.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from enum import Enum
from typing import Optional, List


# --------------------------------------------------------------------------- #
# Enumeraciones de apoyo
# --------------------------------------------------------------------------- #

class RolUsuario(str, Enum):
    """Roles posibles dentro del equipo evaluador / usuarios de la app."""
    EDUCADOR_DIFERENCIAL = "Educador/a Diferencial"
    PSICOLOGO = "Psicologo/a"
    PSICOPEDAGOGO = "Psicopedagogo/a"
    FONOAUDIOLOGO = "Fonoaudiologo/a"
    TERAPEUTA_OCUPACIONAL = "Terapeuta Ocupacional"
    KINESIOLOGO = "Kinesiologo/a"
    MEDICO = "Medico/a"
    DIRECTOR = "Director/a de Establecimiento"
    ADMINISTRADOR = "Administrador/a del Sistema"
    OTRO = "Otro/a Profesional"


class TipoNEE(str, Enum):
    """Tipo de Necesidad Educativa Especial, segun nomenclatura del Decreto 170 / FUDEI."""
    TRANSITORIA = "NEET"
    PERMANENTE = "NEEP"
    NO_DEFINIDA = "Sin definir"


class EstadoEvaluacion(str, Enum):
    """Ciclo de vida de un informe/evaluacion dentro de la app."""
    BORRADOR = "borrador"
    VALIDADA = "validada"
    CON_OBSERVACIONES = "con_observaciones"
    EXPORTADA = "exportada"


def _hoy_iso() -> str:
    return date.today().isoformat()


# --------------------------------------------------------------------------- #
# Estudiante
# --------------------------------------------------------------------------- #

@dataclass
class Estudiante:
    """Representa a un/a estudiante evaluado/a (Antecedentes de Identificacion, FUDEI)."""

    nombre_completo: str
    run: Optional[str] = None               # RUN/RUT del estudiante (puede ser None si aun no tiene)
    fecha_nacimiento: Optional[str] = None  # ISO-8601 (YYYY-MM-DD)
    curso_actual: Optional[str] = None
    establecimiento: Optional[str] = None
    region: Optional[str] = None
    comuna: Optional[str] = None
    diagnostico_principal: Optional[str] = None
    tipo_nee: str = TipoNEE.NO_DEFINIDA.value
    id: Optional[int] = None
    creado_en: str = field(default_factory=_hoy_iso)

    @staticmethod
    def from_row(row) -> "Estudiante":
        return Estudiante(
            id=row["id"],
            nombre_completo=row["nombre_completo"],
            run=row["run"],
            fecha_nacimiento=row["fecha_nacimiento"],
            curso_actual=row["curso_actual"],
            establecimiento=row["establecimiento"],
            region=row["region"],
            comuna=row["comuna"],
            diagnostico_principal=row["diagnostico_principal"],
            tipo_nee=row["tipo_nee"],
            creado_en=row["creado_en"],
        )

    def to_dict(self) -> dict:
        return asdict(self)


# --------------------------------------------------------------------------- #
# Usuario (profesional que usa la app / firma evaluaciones)
# --------------------------------------------------------------------------- #

@dataclass
class Usuario:
    """Representa a un/a profesional del equipo evaluador (usuario de la app)."""

    nombre_completo: str
    rol: str = RolUsuario.OTRO.value
    profesion: Optional[str] = None
    correo: Optional[str] = None
    telefono: Optional[str] = None
    activo: bool = True
    id: Optional[int] = None
    creado_en: str = field(default_factory=_hoy_iso)

    @staticmethod
    def from_row(row) -> "Usuario":
        return Usuario(
            id=row["id"],
            nombre_completo=row["nombre_completo"],
            rol=row["rol"],
            profesion=row["profesion"],
            correo=row["correo"],
            telefono=row["telefono"],
            activo=bool(row["activo"]),
            creado_en=row["creado_en"],
        )

    def to_dict(self) -> dict:
        return asdict(self)

    def es_idoneo_para(self, diagnostico: str) -> bool:
        """
        Heuristica simple de idoneidad profesional: el rol de este usuario,
        es razonable como evaluador para el tipo de diagnostico indicado.
        Esto es una aproximacion configurable y editable, no una interpretacion
        legal definitiva del Decreto 170 (ver validator.py para el detalle).
        """
        diagnostico = (diagnostico or "").lower()
        mapa_idoneidad = {
            "lenguaje": {RolUsuario.FONOAUDIOLOGO.value, RolUsuario.EDUCADOR_DIFERENCIAL.value},
            "motor": {RolUsuario.TERAPEUTA_OCUPACIONAL.value, RolUsuario.KINESIOLOGO.value},
            "intelectual": {RolUsuario.PSICOLOGO.value, RolUsuario.EDUCADOR_DIFERENCIAL.value},
            "autismo": {RolUsuario.PSICOLOGO.value, RolUsuario.EDUCADOR_DIFERENCIAL.value},
        }
        for clave, roles_validos in mapa_idoneidad.items():
            if clave in diagnostico and self.rol in roles_validos:
                return True
        # Por defecto, un/a Educador/a Diferencial o Psicologo/a se consideran
        # idoneos como evaluadores base para cualquier diagnostico.
        return self.rol in {RolUsuario.EDUCADOR_DIFERENCIAL.value, RolUsuario.PSICOLOGO.value}


# --------------------------------------------------------------------------- #
# Evaluacion (informe generado por la app)
# --------------------------------------------------------------------------- #

@dataclass
class Evaluacion:
    """
    Representa un informe/evaluacion generado (o en curso) por EvaluaLite,
    asociado a un estudiante y, opcionalmente, a un usuario responsable.
    """

    estudiante_id: int
    contenido: str                          # Texto completo del informe (borrador de IA + ediciones)
    pauta_aplicada: Optional[str] = None    # p.ej. "Decreto 170 - PACI"
    modelo_ia_usado: Optional[str] = None   # p.ej. "phi3:mini"
    usuario_id: Optional[int] = None        # Profesional responsable (FK -> usuarios.id)
    fecha_evaluacion: str = field(default_factory=_hoy_iso)
    fecha_consentimiento_familia: Optional[str] = None
    fecha_proxima_revaluacion: Optional[str] = None
    equipo_evaluador: List[str] = field(default_factory=list)  # Roles/nombres involucrados
    estado: str = EstadoEvaluacion.BORRADOR.value
    ruta_pdf_exportado: Optional[str] = None
    id: Optional[int] = None
    creado_en: str = field(default_factory=_hoy_iso)

    @staticmethod
    def from_row(row) -> "Evaluacion":
        import json
        equipo_raw = row["equipo_evaluador"]
        try:
            equipo = json.loads(equipo_raw) if equipo_raw else []
        except (ValueError, TypeError):
            equipo = []
        return Evaluacion(
            id=row["id"],
            estudiante_id=row["estudiante_id"],
            usuario_id=row["usuario_id"],
            contenido=row["contenido"],
            pauta_aplicada=row["pauta_aplicada"],
            modelo_ia_usado=row["modelo_ia_usado"],
            fecha_evaluacion=row["fecha_evaluacion"],
            fecha_consentimiento_familia=row["fecha_consentimiento_familia"],
            fecha_proxima_revaluacion=row["fecha_proxima_revaluacion"],
            equipo_evaluador=equipo,
            estado=row["estado"],
            ruta_pdf_exportado=row["ruta_pdf_exportado"],
            creado_en=row["creado_en"],
        )

    def to_dict(self) -> dict:
        return asdict(self)

    def fecha_evaluacion_como_date(self) -> Optional[date]:
        """Convierte fecha_evaluacion (ISO) a `date`, o None si no es parseable."""
        try:
            return datetime.strptime(self.fecha_evaluacion, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None

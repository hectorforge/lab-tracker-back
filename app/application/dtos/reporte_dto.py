from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ParametrosReporteDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    formato: str = Field(
        default="excel",
        description="Formato del reporte: 'excel' o 'pdf'.",
    )
    fecha_desde: Optional[date] = Field(
        default=None, description="Fecha de inicio del rango (YYYY-MM-DD)."
    )
    fecha_hasta: Optional[date] = Field(
        default=None, description="Fecha de fin del rango (YYYY-MM-DD)."
    )
    laboratorio_id: Optional[int] = Field(
        default=None, gt=0, description="Filtrar por laboratorio."
    )
    horario_id: Optional[int] = Field(
        default=None, gt=0, description="Filtrar por horario/turno."
    )
    equipo_id: Optional[int] = Field(
        default=None, gt=0, description="Filtrar por equipo."
    )
    docente: Optional[str] = Field(
        default=None, max_length=120, description="Filtrar por docente responsable."
    )
    carrera: Optional[str] = Field(
        default=None, max_length=120, description="Filtrar por carrera de alumnos."
    )
    estado: Optional[str] = Field(
        default=None, max_length=50, description="Filtrar por estado del registro."
    )

    @field_validator("formato")
    @classmethod
    def validar_formato(cls, valor: str) -> str:
        formato = valor.strip().lower()
        if formato not in ("excel", "pdf"):
            raise ValueError("El formato debe ser 'excel' o 'pdf'.")
        return formato

    @field_validator("fecha_hasta")
    @classmethod
    def validar_rango_fechas(cls, valor, info):
        if valor and info.data.get("fecha_desde") and valor < info.data["fecha_desde"]:
            raise ValueError("La fecha hasta no puede ser anterior a la fecha desde.")
        return valor


class DatosReporteEquiposDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo_patrimonial: str
    categoria: str
    marca: str
    modelo: str
    numero_serie: Optional[str]
    estado: str
    laboratorio: str
    trabajo_en: Optional[str]
    costo_estimado: Optional[float]
    fecha_adquisicion: Optional[date]
    proveedor: Optional[str]


class DatosReporteIncidenciasDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    descripcion: str
    prioridad: str
    estado: str
    fecha_reporte: datetime
    fecha_resolucion: Optional[datetime]
    reportado_por: str
    equipo: Optional[str]
    workstation: Optional[str]


class DatosReporteHorariosDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre_turno: str
    docente_responsable: str
    fecha: date
    hora_inicio: str
    hora_fin: str
    estado: str
    laboratorio: str
    cantidad_asignaciones: int


class DatosReporteMatriculasDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo_alumno: str
    nombres_alumno: str
    apellidos_alumno: str
    carrera: str
    horario_turno: str
    fecha_matricula: datetime
    estado: str


class DatosReporteLaboratoriosDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    codigo: str
    nombre: str
    ubicacion: str
    capacidad_workstations: int
    estado: str
    url_imagen: Optional[str]


class ResultadoReporteDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tipo_reporte: str
    formato: str
    total_registros: int
    fecha_generacion: datetime
    descarga_url: str
    archivo_nombre: str

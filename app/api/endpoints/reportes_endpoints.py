"""Endpoints de reportes institucionales (Excel y PDF).

Restringidos a los roles ``administrador`` y ``gestion_laboratorios``.
"""

import os

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import get_paginacion
from app.api.security import requiere_admin_o_gestion, requiere_admin_o_docente
from app.application.dtos import (
    DatosReporteEquiposDTO,
    DatosReporteHorariosDTO,
    DatosReporteIncidenciasDTO,
    DatosReporteLaboratoriosDTO,
    DatosReporteMatriculasDTO,
    ParametrosReporteDTO,
    ResultadoReporteDTO,
)
from app.application.interfaces import AbstractReporteService
from app.application.services import ReporteService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.database.config import settings
from app.infrastructure.repositories import (
    AlumnoRepository,
    EquipoRepository,
    HorarioRepository,
    IncidenteRepository,
    LaboratorioRepository,
    MatriculaRepository,
)

router = APIRouter(prefix="/reportes", tags=["Reportes"])


def get_reporte_service(
    session: Session = Depends(get_session),
) -> AbstractReporteService:
    return ReporteService(
        equipo_repo=EquipoRepository(session),
        laboratorio_repo=LaboratorioRepository(session),
        horario_repo=HorarioRepository(session),
        alumno_repo=AlumnoRepository(session),
        matricula_repo=MatriculaRepository(session),
        incidente_repo=IncidenteRepository(session),
    )


@router.get(
    "/equipos",
    response_model=ApiResponse[ResultadoReporteDTO],
    status_code=status.HTTP_200_OK,
    summary="Reporte de equipos",
    description=(
        "Genera un reporte con el estado y detalle de todos los equipos "
        "inventariados: código patrimonial, categoría, marca, modelo, estado, "
        "laboratorio, workstation, costo estimado y fecha de adquisición. "
        "Disponible en Excel y PDF."
    ),
    responses={
        200: {
            "description": "Reporte generado correctamente.",
            "model": ApiResponse[ResultadoReporteDTO],
        },
        401: {
            "description": "Token de acceso inválido o expirado.",
            "model": ApiResponse[None],
        },
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        500: {
            "description": "Error al generar el reporte.",
            "model": ApiResponse[None],
        },
    },
)
def reporte_equipos(
    formato: str = Query(
        default="excel",
        description="Formato de salida: 'excel' o 'pdf'.",
    ),
    laboratorio_id: int | None = Query(
        default=None, description="Filtrar por ID de laboratorio."
    ),
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_gestion),
):
    """Genera el reporte de equipos en el formato solicitado."""
    params = ParametrosReporteDTO(
        formato=formato, laboratorio_id=laboratorio_id
    )
    return ApiResponse.ok(
        servicio.reporte_equipos(params),
        message="Reporte de equipos generado correctamente.",
    )


@router.get(
    "/incidencias",
    response_model=ApiResponse[ResultadoReporteDTO],
    status_code=status.HTTP_200_OK,
    summary="Reporte de incidencias",
    description=(
        "Genera un reporte con el estado e historial de incidencias reportadas: "
        "descripción, prioridad, estado, fechas, responsable y equipo/workstation afectado."
    ),
    responses={
        200: {
            "description": "Reporte generado correctamente.",
            "model": ApiResponse[ResultadoReporteDTO],
        },
        401: {"description": "Token inválido o expirado.", "model": ApiResponse[None]},
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        500: {
            "description": "Error al generar el reporte.",
            "model": ApiResponse[None],
        },
    },
)
def reporte_incidencias(
    formato: str = Query(default="excel", description="Formato: 'excel' o 'pdf'."),
    equipo_id: int | None = Query(
        default=None, description="Filtrar por ID de equipo."
    ),
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_gestion),
):
    """Genera el reporte de incidencias en el formato solicitado."""
    params = ParametrosReporteDTO(formato=formato, equipo_id=equipo_id)
    return ApiResponse.ok(
        servicio.reporte_incidencias(params),
        message="Reporte de incidencias generado correctamente.",
    )


@router.get(
    "/horarios",
    response_model=ApiResponse[ResultadoReporteDTO],
    status_code=status.HTTP_200_OK,
    summary="Reporte de horarios y asignaciones",
    description=(
        "Genera un reporte de horarios/turnos con docente responsable, fecha, "
        "rango horario, estado, laboratorio y cantidad de asignaciones de workstation."
    ),
    responses={
        200: {
            "description": "Reporte generado correctamente.",
            "model": ApiResponse[ResultadoReporteDTO],
        },
        401: {"description": "Token inválido o expirado.", "model": ApiResponse[None]},
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        500: {
            "description": "Error al generar el reporte.",
            "model": ApiResponse[None],
        },
    },
)
def reporte_horarios(
    formato: str = Query(default="excel", description="Formato: 'excel' o 'pdf'."),
    laboratorio_id: int | None = Query(
        default=None, description="Filtrar por ID de laboratorio."
    ),
    docente: str | None = Query(
        default=None, description="Filtrar por nombre del docente responsable."
    ),
    fecha_desde: str | None = Query(
        default=None, description="Fecha desde (YYYY-MM-DD)."
    ),
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_docente),
):
    """Genera el reporte de horarios y asignaciones en el formato solicitado."""
    params = ParametrosReporteDTO(
        formato=formato,
        laboratorio_id=laboratorio_id,
        fecha_desde=fecha_desde,
    )
    # Filtrar por docente si se proporciona
    if docente:
        params.docente = docente  # type: ignore[attr-defined]
    return ApiResponse.ok(
        servicio.reporte_horarios(params),
        message="Reporte de horarios generado correctamente.",
    )


@router.get(
    "/matriculas",
    response_model=ApiResponse[ResultadoReporteDTO],
    status_code=status.HTTP_200_OK,
    summary="Reporte de matrículas",
    description=(
        "Genera un reporte de alumnos matriculados por turno: código, nombres, "
        "apellidos, carrera, horario y estado de matrícula."
    ),
    responses={
        200: {
            "description": "Reporte generado correctamente.",
            "model": ApiResponse[ResultadoReporteDTO],
        },
        401: {"description": "Token inválido o expirado.", "model": ApiResponse[None]},
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        500: {
            "description": "Error al generar el reporte.",
            "model": ApiResponse[None],
        },
    },
)
def reporte_matriculas(
    formato: str = Query(default="excel", description="Formato: 'excel' o 'pdf'."),
    horario_id: int | None = Query(
        default=None, description="Filtrar por ID de horario (turno)."
    ),
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_docente),
):
    """Genera el reporte de matrículas en el formato solicitado."""
    params = ParametrosReporteDTO(formato=formato, laboratorio_id=horario_id)
    return ApiResponse.ok(
        servicio.reporte_matriculas(params),
        message="Reporte de matrículas generado correctamente.",
    )


@router.get(
    "/laboratorios",
    response_model=ApiResponse[ResultadoReporteDTO],
    status_code=status.HTTP_200_OK,
    summary="Reporte de laboratorios",
    description=(
        "Genera un reporte del estado de los laboratorios: código, nombre, "
        "ubicación, capacidad de workstations y estado actual."
    ),
    responses={
        200: {
            "description": "Reporte generado correctamente.",
            "model": ApiResponse[ResultadoReporteDTO],
        },
        401: {"description": "Token inválido o expirado.", "model": ApiResponse[None]},
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        500: {
            "description": "Error al generar el reporte.",
            "model": ApiResponse[None],
        },
    },
)
def reporte_laboratorios(
    formato: str = Query(default="excel", description="Formato: 'excel' o 'pdf'."),
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_gestion),
):
    """Genera el reporte de laboratorios en el formato solicitado."""
    params = ParametrosReporteDTO(formato=formato)
    return ApiResponse.ok(
        servicio.reporte_laboratorios(params),
        message="Reporte de laboratorios generado correctamente.",
    )


@router.get(
    "/descargar/{nombre_archivo}",
    status_code=status.HTTP_200_OK,
    summary="Descargar reporte generado",
    description=(
        "Descarga el archivo de reporte generado previamente (Excel o PDF). "
        "El ``nombre_archivo`` se obtiene en el campo ``archivo_nombre`` de la "
        "respuesta del endpoint de reporte correspondiente."
    ),
    responses={
        200: {
            "description": "Archivo del reporte para descarga.",
            "content": {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {},
                "application/pdf": {},
            },
        },
        401: {"description": "Token inválido o expirado.", "model": ApiResponse[None]},
        403: {
            "description": "El rol del usuario no tiene permiso para reportes.",
            "model": ApiResponse[None],
        },
        404: {
            "description": "El reporte solicitado no existe.",
            "model": ApiResponse[None],
        },
    },
)
def descargar_reporte(
    nombre_archivo: str,
    servicio: AbstractReporteService = Depends(get_reporte_service),
    _: Usuario = Depends(requiere_admin_o_gestion),
):
    """Devuelve el archivo binario del reporte para descarga directa."""
    servicio.descargar_reporte(nombre_archivo)  # valida existencia
    if nombre_archivo.endswith(".xlsx"):
        media_type = (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    elif nombre_archivo.endswith(".pdf"):
        media_type = "application/pdf"
    else:
        media_type = "application/octet-stream"
    return FileResponse(
        path=os.path.join(settings.REPORTES_PATH or "./reportes", nombre_archivo),
        media_type=media_type,
        filename=nombre_archivo,
    )

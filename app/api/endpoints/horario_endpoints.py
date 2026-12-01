"""Endpoints de gestión de horarios y asignaciones de workstation."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    AsignacionDTO,
    CrearAsignacionDTO,
    CrearHorarioDTO,
    HorarioDTO,
)
from app.application.interfaces import AbstractHorarioService
from app.application.services import HorarioService
from app.domain.entities import EstadoHorario, Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    HorarioRepository,
    LaboratorioRepository,
    WorkstationRepository,
)

router = APIRouter(
    prefix="/horarios",
    tags=["Horarios y Responsabilidad"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de horario o asignación"},
    },
)


def get_horario_service(
    session: Session = Depends(get_session),
) -> AbstractHorarioService:
    return HorarioService(
        horario_repo=HorarioRepository(session),
        lab_repo=LaboratorioRepository(session),
        ws_repo=WorkstationRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[HorarioDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear horario",
    description=(
        "Programa un turno en un laboratorio validando disponibilidad del "
        "laboratorio y ausencia de cruces de horario. Solo ``administrador``."
    ),
    responses={
        201: {"description": "Horario creado.", "model": ApiResponse[HorarioDTO]},
        400: {
            "description": "Laboratorio no disponible o rango inválido.",
            "model": ApiResponse[None],
        },
        404: {"description": "Laboratorio no encontrado.", "model": ApiResponse[None]},
        409: {
            "description": "Horario activo que se cruza con el rango solicitado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
    },
)
def crear_horario(
    data: CrearHorarioDTO,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Programa un turno validando disponibilidad y ausencia de cruces."""
    return ApiResponse.ok(
        service.crear_horario(data),
        message="Horario registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[HorarioDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar horarios",
    description=(
        "Lista horarios paginados con filtros opcionales por laboratorio, fecha y estado."
    ),
    responses={
        200: {
            "description": "Lista paginada de horarios.",
            "model": ApiResponse[Pagina[HorarioDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_horarios(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    laboratorio_id: int | None = Query(default=None, description="Filtrar por laboratorio."),
    fecha: date | None = Query(default=None, description="Filtrar por fecha del turno."),
    estado: Optional[EstadoHorario] = Query(default=None, description="Filtrar por estado."),
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista horarios paginados con filtros opcionales."""
    return ApiResponse.ok(
        service.listar_horarios(paginacion, laboratorio_id, fecha, estado),
        message="Lista de horarios obtenida correctamente.",
    )


@router.get(
    "/{horario_id}",
    response_model=ApiResponse[HorarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener horario por ID",
    description="Devuelve los detalles de un horario por su identificador.",
    responses={
        200: {"description": "Horario encontrado.", "model": ApiResponse[HorarioDTO]},
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_horario(
    horario_id: int,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene un horario por su identificador."""
    return ApiResponse.ok(
        service.obtener_horario(horario_id),
        message="Horario obtenido correctamente.",
    )


@router.patch(
    "/{horario_id}/iniciar",
    response_model=ApiResponse[HorarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Iniciar turno",
    description=(
        "Cambia el estado de un horario programado a ``en_curso``. "
        "Solo ``administrador``."
    ),
    responses={
        200: {"description": "Turno iniciado.", "model": ApiResponse[HorarioDTO]},
        400: {
            "description": "Solo se puede iniciar un turno programado.",
            "model": ApiResponse[None],
        },
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def iniciar_turno(
    horario_id: int,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Inicia un turno programado."""
    return ApiResponse.ok(
        service.iniciar_turno(horario_id),
        message="Turno iniciado correctamente.",
    )


@router.patch(
    "/{horario_id}/finalizar",
    response_model=ApiResponse[HorarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Finalizar turno",
    description=(
        "Cambia el estado de un horario programado o en curso a ``finalizado``. "
        "Solo ``administrador``."
    ),
    responses={
        200: {"description": "Turno finalizado.", "model": ApiResponse[HorarioDTO]},
        400: {
            "description": "Solo se pueden finalizar turnos programados o en curso.",
            "model": ApiResponse[None],
        },
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def finalizar_turno(
    horario_id: int,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Finaliza un turno activo."""
    return ApiResponse.ok(
        service.finalizar_turno(horario_id),
        message="Turno finalizado correctamente.",
    )


@router.patch(
    "/{horario_id}/cancelar",
    response_model=ApiResponse[HorarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Cancelar turno",
    description=(
        "Cancela un horario que se encontraba programado. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Turno cancelado.", "model": ApiResponse[HorarioDTO]},
        400: {
            "description": "Solo se pueden cancelar turnos programados.",
            "model": ApiResponse[None],
        },
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def cancelar_turno(
    horario_id: int,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Cancela un horario programado."""
    return ApiResponse.ok(
        service.cancelar_turno(horario_id),
        message="Turno cancelado correctamente.",
    )


@router.post(
    "/{horario_id}/asignaciones",
    response_model=ApiResponse[AsignacionDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Asignar workstation a alumno",
    description=(
        "Asigna un alumno responsable de una workstation durante un turno. "
        "Valida que la workstation pertenezca al laboratorio del turno, esté "
        "disponible y que no tenga ya otro alumno ni el alumno otra workstation. "
        "Solo ``administrador``."
    ),
    responses={
        201: {"description": "Asignación creada.", "model": ApiResponse[AsignacionDTO]},
        400: {
            "description": "Turno no activo, workstation de otro laboratorio o no disponible.",
            "model": ApiResponse[None],
        },
        404: {
            "description": "Horario o workstation no encontrado.",
            "model": ApiResponse[None],
        },
        409: {
            "description": "Workstation o alumno ya asignados en este turno.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def asignar_workstation_en_turno(
    horario_id: int,
    data: CrearAsignacionDTO,
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Asigna un alumno a una workstation en un turno."""
    return ApiResponse.ok(
        service.asignar_workstation(horario_id, data),
        message="Workstation asignada correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/{horario_id}/asignaciones",
    response_model=ApiResponse[Pagina[AsignacionDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar asignaciones del turno",
    description="Lista paginadamente las asignaciones de workstation registradas en un turno.",
    responses={
        200: {
            "description": "Asignaciones del turno paginadas.",
            "model": ApiResponse[Pagina[AsignacionDTO]],
        },
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_asignaciones_turno(
    horario_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista asignaciones de un turno."""
    return ApiResponse.ok(
        service.listar_asignaciones_turno(paginacion, horario_id),
        message="Asignaciones del turno obtenidas correctamente.",
    )


@router.get(
    "/alumnos/{codigo_alumno}/historial",
    response_model=ApiResponse[Pagina[AsignacionDTO]],
    status_code=status.HTTP_200_OK,
    summary="Historial de asignaciones de un alumno",
    description=(
        "Consulta el historial paginado de puestos de workstation asignados a "
        "un alumno a lo largo de los turnos."
    ),
    responses={
        200: {
            "description": "Historial de asignaciones del alumno.",
            "model": ApiResponse[Pagina[AsignacionDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def historial_responsabilidad_alumno(
    codigo_alumno: str,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene el historial de puestos asignados a un alumno."""
    return ApiResponse.ok(
        service.consultar_historial_alumno(paginacion, codigo_alumno),
        message="Historial del alumno obtenido correctamente.",
    )


@router.get(
    "/por-docente/{docente}",
    response_model=ApiResponse[Pagina[HorarioDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar horarios por docente",
    description=(
        "Lista los horarios/turnos asignados a un docente específico. "
        "Filtra por el nombre del docente responsable (campo ``docente_responsable``)."
    ),
    responses={
        200: {
            "description": "Horarios del docente.",
            "model": ApiResponse[Pagina[HorarioDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_horarios_por_docente(
    docente: str,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractHorarioService = Depends(get_horario_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista horarios filtrados por docente responsable."""
    return ApiResponse.ok(
        service.listar_por_docente(paginacion, docente),
        message="Horarios del docente obtenidos correctamente.",
    )

"""Endpoints de gestión de incidentes y mantenimiento."""

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_admin_o_docente, requiere_lectura
from app.application.dtos import (
    ActualizarEstadoIncidenteDTO,
    CrearIncidenteDTO,
    IncidenteDTO,
)
from app.application.interfaces import AbstractIncidenteService
from app.application.services import IncidenteService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    EquipoRepository,
    IncidenteRepository,
    WorkstationRepository,
)

router = APIRouter(
    prefix="/incidentes",
    tags=["Incidentes y Mantenimiento"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        400: {"description": "Datos inválidos"},
    },
)


def get_incidente_service(
    session: Session = Depends(get_session),
) -> AbstractIncidenteService:
    return IncidenteService(
        incidente_repo=IncidenteRepository(session),
        equipo_repo=EquipoRepository(session),
        ws_repo=WorkstationRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[IncidenteDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Reportar incidente",
    description=(
        "Registra un incidente vinculado a una workstation o equipo, "
        "marcándolo como con falla. Permite adjuntar enlaces a fotos del fallo. "
        "Accesible para ``administrador`` y ``docente``."
    ),
    responses={
        201: {"description": "Incidente reportado.", "model": ApiResponse[IncidenteDTO]},
        400: {
            "description": "Equipo no pertenece a la workstation o datos inválidos.",
            "model": ApiResponse[None],
        },
        404: {
            "description": "Equipo o workstation no encontrado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {
            "description": "Solo administrador o docente pueden reportar.",
            "model": ApiResponse[None],
        },
    },
)
def reportar_incidente(
    data: CrearIncidenteDTO,
    service: AbstractIncidenteService = Depends(get_incidente_service),
    _: Usuario = Depends(requiere_admin_o_docente),
):
    """Registra un incidente y marca el equipo/puesto como con falla."""
    return ApiResponse.ok(
        service.reportar_incidente(data),
        message="Incidente reportado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[IncidenteDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar incidentes",
    description=(
        "Lista incidentes con paginación y filtros opcionales por estado "
        "pendiente, equipo o workstation. Accesible para roles de lectura."
    ),
    responses={
        200: {
            "description": "Lista paginada de incidentes.",
            "model": ApiResponse[Pagina[IncidenteDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_incidentes(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    solo_pendientes: bool = Query(
        default=False, description="Solo incidentes pendientes o en proceso."
    ),
    service: AbstractIncidenteService = Depends(get_incidente_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista incidentes con filtros opcionales."""
    return ApiResponse.ok(
        service.listar_incidentes(paginacion, solo_pendientes),
        message="Lista de incidentes obtenida correctamente.",
    )


@router.get(
    "/equipo/{equipo_id}",
    response_model=ApiResponse[Pagina[IncidenteDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar incidentes por equipo",
    description="Lista el historial paginado de incidentes reportados sobre un equipo físico.",
    responses={
        200: {
            "description": "Incidentes del equipo paginados.",
            "model": ApiResponse[Pagina[IncidenteDTO]],
        },
        404: {"description": "Equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_incidentes_por_equipo(
    equipo_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractIncidenteService = Depends(get_incidente_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista incidentes de un equipo."""
    return ApiResponse.ok(
        service.listar_por_equipo(paginacion, equipo_id),
        message="Incidentes del equipo obtenidos correctamente.",
    )


@router.get(
    "/workstation/{workstation_id}",
    response_model=ApiResponse[Pagina[IncidenteDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar incidentes por workstation",
    description="Lista el historial paginado de incidentes reportados sobre una workstation.",
    responses={
        200: {
            "description": "Incidentes de la workstation paginados.",
            "model": ApiResponse[Pagina[IncidenteDTO]],
        },
        404: {"description": "Workstation no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_incidentes_por_workstation(
    workstation_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractIncidenteService = Depends(get_incidente_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista incidentes de una workstation."""
    return ApiResponse.ok(
        service.listar_por_workstation(paginacion, workstation_id),
        message="Incidentes de la workstation obtenidos correctamente.",
    )


@router.patch(
    "/{incidente_id}/estado",
    response_model=ApiResponse[IncidenteDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar estado de incidente",
    description=(
        "Cambia el estado de un incidente y sincroniza el estado operativo del "
        "equipo/workstation. Al resolver, agrega imágenes de reparación. "
        "Accesible para ``administrador`` y ``docente``."
    ),
    responses={
        200: {"description": "Estado actualizado.", "model": ApiResponse[IncidenteDTO]},
        404: {"description": "Incidente no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {
            "description": "Solo administrador o docente pueden actualizar.",
            "model": ApiResponse[None],
        },
    },
)
def actualizar_estado_incidente(
    incidente_id: int,
    data: ActualizarEstadoIncidenteDTO,
    service: AbstractIncidenteService = Depends(get_incidente_service),
    _: Usuario = Depends(requiere_admin_o_docente),
):
    """Actualiza el estado de un incidente y sincroniza el equipo/workstation."""
    return ApiResponse.ok(
        service.actualizar_estado(incidente_id, data),
        message="Estado del incidente actualizado correctamente.",
    )

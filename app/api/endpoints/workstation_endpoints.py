"""Endpoints de gestión de workstations (puestos de trabajo)."""

from fastapi import APIRouter, Depends, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ActualizarWorkstationDTO,
    CrearWorkstationDTO,
    WorkstationDTO,
)
from app.application.interfaces import AbstractWorkstationService
from app.application.services import WorkstationService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    LaboratorioRepository,
    WorkstationRepository,
)

router = APIRouter(
    prefix="/workstations",
    tags=["Workstations"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_workstation_service(
    session: Session = Depends(get_session),
) -> AbstractWorkstationService:
    return WorkstationService(
        ws_repo=WorkstationRepository(session),
        lab_repo=LaboratorioRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[WorkstationDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear workstation",
    description=(
        "Registra una workstation en un laboratorio validando que no se exceda "
        "la capacidad del laboratorio y que el código no se duplique. "
        "Solo ``administrador``."
    ),
    responses={
        201: {"description": "Workstation creada.", "model": ApiResponse[WorkstationDTO]},
        400: {
            "description": "Código duplicado o laboratorio sin capacidad.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
        404: {"description": "Laboratorio no encontrado.", "model": ApiResponse[None]},
    },
)
def crear_workstation(
    data: CrearWorkstationDTO,
    service: AbstractWorkstationService = Depends(get_workstation_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra una workstation respetando la capacidad del laboratorio."""
    return ApiResponse.ok(
        service.crear_workstation(data),
        message="Workstation registrada correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/laboratorio/{lab_id}",
    response_model=ApiResponse[Pagina[WorkstationDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar workstations por laboratorio",
    description=(
        "Lista las workstations de un laboratorio específico con paginación."
    ),
    responses={
        200: {
            "description": "Workstations del laboratorio.",
            "model": ApiResponse[Pagina[WorkstationDTO]],
        },
        404: {"description": "Laboratorio no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_workstations_por_laboratorio(
    lab_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractWorkstationService = Depends(get_workstation_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista workstations de un laboratorio."""
    return ApiResponse.ok(
        service.listar_por_laboratorio(paginacion, lab_id),
        message="Workstations del laboratorio obtenidas correctamente.",
    )


@router.get(
    "/{workstation_id}",
    response_model=ApiResponse[WorkstationDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener workstation por ID",
    description="Devuelve los detalles de una workstation por su identificador.",
    responses={
        200: {"description": "Workstation encontrada.", "model": ApiResponse[WorkstationDTO]},
        404: {"description": "Workstation no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_workstation(
    workstation_id: int,
    service: AbstractWorkstationService = Depends(get_workstation_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene una workstation por su identificador."""
    return ApiResponse.ok(
        service.obtener_workstation(workstation_id),
        message="Workstation obtenida correctamente.",
    )


@router.put(
    "/{workstation_id}",
    response_model=ApiResponse[WorkstationDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar workstation",
    description=(
        "Actualiza una workstation existente validando cambio de laboratorio y "
        "disponibilidad de capacidad. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Workstation actualizada.", "model": ApiResponse[WorkstationDTO]},
        400: {"description": "Código duplicado o sin capacidad.", "model": ApiResponse[None]},
        404: {
            "description": "Workstation o laboratorio no encontrado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_workstation(
    workstation_id: int,
    data: ActualizarWorkstationDTO,
    service: AbstractWorkstationService = Depends(get_workstation_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza una workstation existente."""
    return ApiResponse.ok(
        service.actualizar_workstation(workstation_id, data),
        message="Workstation actualizada correctamente.",
    )


@router.delete(
    "/{workstation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar workstation",
    description="Elimina una workstation del laboratorio. Solo ``administrador``.",
    responses={
        204: {"description": "Workstation eliminada."},
        404: {"description": "Workstation no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_workstation(
    workstation_id: int,
    service: AbstractWorkstationService = Depends(get_workstation_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina una workstation del laboratorio."""
    service.eliminar_workstation(workstation_id)

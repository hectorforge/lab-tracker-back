"""Endpoints de gestión de laboratorios."""

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.security import requiere_admin, requiere_lectura
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.application.dtos import (
    ActualizarLaboratorioDTO,
    CrearLaboratorioDTO,
    LaboratorioDTO,
)
from app.application.interfaces import AbstractLaboratorioService
from app.application.services import LaboratorioService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    LaboratorioRepository,
    WorkstationRepository,
)

router = APIRouter(
    prefix="/laboratorios",
    tags=["Laboratorios"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_laboratorio_service(
    session: Session = Depends(get_session),
) -> AbstractLaboratorioService:
    return LaboratorioService(
        lab_repo=LaboratorioRepository(session),
        ws_repo=WorkstationRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[LaboratorioDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear laboratorio",
    description=(
        "Registra un nuevo laboratorio en el sistema. "
        "Valida que el código institucional no esté duplicado y que la capacidad "
        "sea mayor a cero. Solo accesible para el rol ``administrador``."
    ),
    responses={
        201: {
            "description": "Laboratorio creado correctamente.",
            "model": ApiResponse[LaboratorioDTO],
        },
        400: {
            "description": "Código duplicado o capacidad inválida.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
    },
)
def crear_laboratorio(
    data: CrearLaboratorioDTO,
    service: AbstractLaboratorioService = Depends(get_laboratorio_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra un laboratorio validando unicidad de código."""
    return ApiResponse.ok(
        service.crear_laboratorio(data),
        message="Laboratorio registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[LaboratorioDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar laboratorios",
    description=(
        "Lista los laboratorios registrados con paginación. "
        "Permite filtrar solo los disponibles. "
        "Accesible para roles: administrador, gestión de laboratorios y docente."
    ),
    responses={
        200: {
            "description": "Lista paginada de laboratorios.",
            "model": ApiResponse[Pagina[LaboratorioDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_laboratorios(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    solo_disponibles: bool = Query(
        default=False, description="Filtrar solo laboratorios disponibles."
    ),
    service: AbstractLaboratorioService = Depends(get_laboratorio_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista laboratorios con paginación y filtro opcional de disponibilidad."""
    return ApiResponse.ok(
        service.listar_laboratorios(paginacion, solo_disponibles),
        message="Lista de laboratorios obtenida correctamente.",
    )


@router.get(
    "/{lab_id}",
    response_model=ApiResponse[LaboratorioDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener laboratorio por ID",
    description=(
        "Devuelve los detalles de un laboratorio específico identificador por su ID."
    ),
    responses={
        200: {
            "description": "Laboratorio encontrado.",
            "model": ApiResponse[LaboratorioDTO],
        },
        404: {
            "description": "Laboratorio no encontrado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_laboratorio(
    lab_id: int,
    service: AbstractLaboratorioService = Depends(get_laboratorio_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene un laboratorio por su identificador."""
    return ApiResponse.ok(
        service.obtener_laboratorio(lab_id),
        message="Laboratorio obtenido correctamente.",
    )


@router.put(
    "/{lab_id}",
    response_model=ApiResponse[LaboratorioDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar laboratorio",
    description=(
        "Actualiza los datos de un laboratorio existente. "
        "Valida unicidad de código y que la nueva capacidad no sea menor a las "
        "workstations ya registradas. Solo accesible para ``administrador``."
    ),
    responses={
        200: {
            "description": "Laboratorio actualizado.",
            "model": ApiResponse[LaboratorioDTO],
        },
        400: {
            "description": "Código duplicado o capacidad insuficiente.",
            "model": ApiResponse[None],
        },
        404: {
            "description": "Laboratorio no encontrado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_laboratorio(
    lab_id: int,
    data: ActualizarLaboratorioDTO,
    service: AbstractLaboratorioService = Depends(get_laboratorio_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un laboratorio validando unicidad y capacidad."""
    return ApiResponse.ok(
        service.actualizar_laboratorio(lab_id, data),
        message="Laboratorio actualizado correctamente.",
    )


@router.delete(
    "/{lab_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar laboratorio",
    description=(
        "Elimina un laboratorio del sistema. Solo accesible para ``administrador``."
    ),
    responses={
        204: {"description": "Laboratorio eliminado."},
        404: {
            "description": "Laboratorio no encontrado.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_laboratorio(
    lab_id: int,
    service: AbstractLaboratorioService = Depends(get_laboratorio_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un laboratorio del sistema."""
    service.eliminar_laboratorio(lab_id)

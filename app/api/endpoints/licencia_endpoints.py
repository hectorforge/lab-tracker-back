"""Endpoints de gestión de licencias de software."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ActualizarLicenciaDTO,
    CrearLicenciaDTO,
    LicenciaDTO,
)
from app.application.interfaces import AbstractLicenciaService
from app.application.services import LicenciaService
from app.domain.entities import EstadoLicencia, Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    EquipoRepository,
    LicenciaRepository,
    TipoEquipoRepository,
)

router = APIRouter(
    prefix="/licencias",
    tags=["Licencias de Software"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_licencia_service(
    session: Session = Depends(get_session),
) -> AbstractLicenciaService:
    return LicenciaService(
        licencia_repo=LicenciaRepository(session),
        equipo_repo=EquipoRepository(session),
        tipo_equipo_repo=TipoEquipoRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[LicenciaDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear licencia",
    description=(
        "Registra una licencia de software asociada a un equipo o tipo de equipo. "
        "Valida unicidad de código, vigencia y que el equipo/tipo existan. "
        "Solo ``administrador``."
    ),
    responses={
        201: {"description": "Licencia creada.", "model": ApiResponse[LicenciaDTO]},
        400: {
            "description": "Código duplicado, licencia vencida activa o asociaciones inválidas.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
        404: {
            "description": "Equipo o tipo de equipo no encontrado.",
            "model": ApiResponse[None],
        },
    },
)
def crear_licencia(
    data: CrearLicenciaDTO,
    service: AbstractLicenciaService = Depends(get_licencia_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra una licencia validando equipo, catálogo y unicidad."""
    return ApiResponse.ok(
        service.crear_licencia(data),
        message="Licencia registrada correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[LicenciaDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar licencias",
    description=(
        "Lista licencias con paginación y filtros opcionales por equipo y estado."
    ),
    responses={
        200: {
            "description": "Lista paginada de licencias.",
            "model": ApiResponse[Pagina[LicenciaDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_licencias(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    equipo_id: Optional[int] = Query(default=None, description="Filtrar por equipo."),
    estado: Optional[EstadoLicencia] = Query(
        default=None, description="Filtrar por estado de vigencia."
    ),
    service: AbstractLicenciaService = Depends(get_licencia_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista licencias con filtros opcionales."""
    return ApiResponse.ok(
        service.listar_licencias(paginacion, equipo_id, estado),
        message="Lista de licencias obtenida correctamente.",
    )


@router.get(
    "/{licencia_id}",
    response_model=ApiResponse[LicenciaDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener licencia por ID",
    description="Devuelve los datos de una licencia por su identificador.",
    responses={
        200: {"description": "Licencia encontrada.", "model": ApiResponse[LicenciaDTO]},
        404: {"description": "Licencia no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_licencia(
    licencia_id: int,
    service: AbstractLicenciaService = Depends(get_licencia_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene una licencia por su identificador."""
    return ApiResponse.ok(
        service.obtener_licencia(licencia_id),
        message="Licencia obtenida correctamente.",
    )


@router.put(
    "/{licencia_id}",
    response_model=ApiResponse[LicenciaDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar licencia",
    description=(
        "Actualiza los datos de una licencia existente. Valida unicidad de código "
        "y que una licencia vencida no quede activa. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Licencia actualizada.", "model": ApiResponse[LicenciaDTO]},
        400: {
            "description": "Código duplicado o asociación inválida.",
            "model": ApiResponse[None],
        },
        404: {"description": "Licencia no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_licencia(
    licencia_id: int,
    data: ActualizarLicenciaDTO,
    service: AbstractLicenciaService = Depends(get_licencia_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza una licencia existente."""
    return ApiResponse.ok(
        service.actualizar_licencia(
            licencia_id, data
        ),
        message="Licencia actualizada correctamente.",
    )


@router.delete(
    "/{licencia_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar licencia",
    description="Elimina una licencia del sistema. Solo ``administrador``.",
    responses={
        204: {"description": "Licencia eliminada."},
        404: {"description": "Licencia no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_licencia(
    licencia_id: int,
    service: AbstractLicenciaService = Depends(get_licencia_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina una licencia del sistema."""
    service.eliminar_licencia(licencia_id)

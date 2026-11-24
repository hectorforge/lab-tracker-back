"""Endpoints de gestión de roles y permisos."""

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin
from app.application.dtos import (
    ActualizarRolDTO,
    CrearRolDTO,
    RolDTO,
)
from app.application.interfaces import AbstractRolService
from app.application.services import RolService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import RolRepository

router = APIRouter(
    prefix="/roles",
    tags=["Roles y Permisos"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Solo administrador"},
        404: {"description": "Rol no encontrado"},
        409: {"description": "Rol en uso o código duplicado"},
    },
)


def get_rol_service(session: Session = Depends(get_session)) -> AbstractRolService:
    return RolService(rol_repo=RolRepository(session))


@router.post(
    "/",
    response_model=ApiResponse[RolDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear rol",
    description=(
        "Registra un rol en el catálogo de permisos del sistema. "
        "El nombre debe ser uno de: administrador, gestion_laboratorios, docente. "
        "Solo ``administrador``."
    ),
    responses={
        201: {"description": "Rol creado.", "model": ApiResponse[RolDTO]},
        400: {"description": "Nombre duplicado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def crear_rol(
    data: CrearRolDTO,
    _: Usuario = Depends(requiere_admin),
    service: AbstractRolService = Depends(get_rol_service),
):
    """Registra un rol validando unicidad de nombre."""
    return ApiResponse.ok(
        service.crear_rol(data),
        message="Rol registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[RolDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar roles",
    description="Lista los roles del sistema con paginación. Solo ``administrador``.",
    responses={
        200: {
            "description": "Lista paginada de roles.",
            "model": ApiResponse[Pagina[RolDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def listar_roles(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    solo_activos: bool = Query(default=False, description="Solo roles activos."),
    service: AbstractRolService = Depends(get_rol_service),
    _: Usuario = Depends(requiere_admin),
):
    """Lista roles paginados."""
    return ApiResponse.ok(
        service.listar_roles(paginacion, solo_activos),
        message="Lista de roles obtenida correctamente.",
    )


@router.get(
    "/{rol_id}",
    response_model=ApiResponse[RolDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener rol por ID",
    description="Devuelve un rol por su identificador. Solo ``administrador``.",
    responses={
        200: {"description": "Rol encontrado.", "model": ApiResponse[RolDTO]},
        404: {"description": "Rol no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def obtener_rol(
    rol_id: int,
    service: AbstractRolService = Depends(get_rol_service),
    _: Usuario = Depends(requiere_admin),
):
    """Obtiene un rol por su identificador."""
    return ApiResponse.ok(
        service.obtener_rol(rol_id),
        message="Rol obtenido correctamente.",
    )


@router.put(
    "/{rol_id}",
    response_model=ApiResponse[RolDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar rol",
    description=(
        "Actualiza un rol existente. Valida unicidad de nombre. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Rol actualizado.", "model": ApiResponse[RolDTO]},
        400: {"description": "Nombre duplicado.", "model": ApiResponse[None]},
        404: {"description": "Rol no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def actualizar_rol(
    rol_id: int,
    data: ActualizarRolDTO,
    service: AbstractRolService = Depends(get_rol_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un rol existente."""
    return ApiResponse.ok(
        service.actualizar_rol(rol_id, data),
        message="Rol actualizado correctamente.",
    )


@router.delete(
    "/{rol_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar rol",
    description=(
        "Elimina un rol que no tenga usuarios asignados. Solo ``administrador``."
    ),
    responses={
        204: {"description": "Rol eliminado."},
        404: {"description": "Rol no encontrado.", "model": ApiResponse[None]},
        409: {
            "description": "Tiene usuarios asignados, no se puede eliminar.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def eliminar_rol(
    rol_id: int,
    service: AbstractRolService = Depends(get_rol_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un rol sin usuarios asignados."""
    service.eliminar_rol(rol_id)

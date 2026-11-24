"""Endpoints de gestión de usuarios internos del sistema."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin
from app.application.dtos import (
    ActualizarUsuarioDTO,
    CrearUsuarioDTO,
    UsuarioDTO,
)
from app.application.interfaces import AbstractUsuarioService
from app.application.services import UsuarioService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import RolRepository, UsuarioRepository

router = APIRouter(
    prefix="/usuarios",
    tags=["Usuarios del Sistema"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Solo administrador"},
        404: {"description": "Usuario o rol no encontrado"},
        409: {"description": "Username o correo duplicado"},
    },
)


def get_usuario_service(
    session: Session = Depends(get_session),
) -> AbstractUsuarioService:
    return UsuarioService(
        usuario_repo=UsuarioRepository(session),
        rol_repo=RolRepository(session),
    )


@router.post(
    "/",
    response_model=ApiResponse[UsuarioDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario",
    description=(
        "Registra un usuario interno con contraseña hasheada, datos personales, "
        "foto (URL) y rol asignado. Valida unicidad de username y correo. "
        "Solo ``administrador``."
    ),
    responses={
        201: {"description": "Usuario creado.", "model": ApiResponse[UsuarioDTO]},
        400: {
            "description": "Username o correo ya en uso, o rol inválido.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
        404: {"description": "Rol no encontrado.", "model": ApiResponse[None]},
    },
)
def crear_usuario(
    data: CrearUsuarioDTO,
    _: Usuario = Depends(requiere_admin),
    service: AbstractUsuarioService = Depends(get_usuario_service),
):
    """Registra un usuario con contraseña hasheada y rol asignado."""
    return ApiResponse.ok(
        service.crear_usuario(data),
        message="Usuario registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[UsuarioDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar usuarios",
    description=(
        "Lista usuarios con paginación y filtros opcionales por rol, estado "
        "y búsqueda de texto. Solo ``administrador``."
    ),
    responses={
        200: {
            "description": "Lista paginada de usuarios.",
            "model": ApiResponse[Pagina[UsuarioDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def listar_usuarios(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    rol_id: Optional[int] = Query(default=None, description="Filtrar por rol."),
    solo_activos: bool = Query(default=False, description="Solo usuarios activos."),
    busqueda: Optional[str] = Query(
        default=None, description="Búsqueda por username, nombres o apellidos."
    ),
    service: AbstractUsuarioService = Depends(get_usuario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Lista usuarios aplicando filtros y paginación."""
    return ApiResponse.ok(
        service.listar_usuarios(paginacion, rol_id, solo_activos, busqueda),
        message="Lista de usuarios obtenida correctamente.",
    )


@router.get(
    "/{usuario_id}",
    response_model=ApiResponse[UsuarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener usuario por ID",
    description="Devuelve los datos de un usuario por su identificador. Solo ``administrador``.",
    responses={
        200: {"description": "Usuario encontrado.", "model": ApiResponse[UsuarioDTO]},
        404: {"description": "Usuario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def obtener_usuario(
    usuario_id: int,
    service: AbstractUsuarioService = Depends(get_usuario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Obtiene un usuario por su identificador."""
    return ApiResponse.ok(
        service.obtener_usuario(usuario_id),
        message="Usuario obtenido correctamente.",
    )


@router.put(
    "/{usuario_id}",
    response_model=ApiResponse[UsuarioDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar usuario",
    description=(
        "Actualiza los datos de un usuario, su foto y opcionalmente su contraseña. "
        "Valida unicidad de username y correo. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Usuario actualizado.", "model": ApiResponse[UsuarioDTO]},
        400: {
            "description": "Username o correo ya pertenecen a otro usuario.",
            "model": ApiResponse[None],
        },
        404: {"description": "Usuario o rol no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def actualizar_usuario(
    usuario_id: int,
    data: ActualizarUsuarioDTO,
    service: AbstractUsuarioService = Depends(get_usuario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un usuario existente."""
    return ApiResponse.ok(
        service.actualizar_usuario(usuario_id, data),
        message="Usuario actualizado correctamente.",
    )


@router.delete(
    "/{usuario_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar usuario",
    description="Elimina un usuario del sistema. Solo ``administrador``.",
    responses={
        204: {"description": "Usuario eliminado."},
        404: {"description": "Usuario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador.", "model": ApiResponse[None]},
    },
)
def eliminar_usuario(
    usuario_id: int,
    service: AbstractUsuarioService = Depends(get_usuario_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un usuario del sistema."""
    service.eliminar_usuario(usuario_id)

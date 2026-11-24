"""Endpoints de gestión del catálogo de tipos de equipo."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ActualizarTipoEquipoDTO,
    CrearTipoEquipoDTO,
    TipoEquipoDTO,
)
from app.application.interfaces import AbstractTipoEquipoService
from app.application.services import TipoEquipoService
from app.domain.entities import CategoriaTipoEquipo, Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import TipoEquipoRepository

router = APIRouter(
    prefix="/tipos-equipo",
    tags=["Catálogo de Tipos de Equipo"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_tipo_equipo_service(
    session: Session = Depends(get_session),
) -> AbstractTipoEquipoService:
    return TipoEquipoService(tipo_equipo_repo=TipoEquipoRepository(session))


@router.post(
    "/",
    response_model=ApiResponse[TipoEquipoDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear tipo de equipo",
    description=(
        "Registra un tipo de equipo en el catálogo institucional con categoría "
        "genérica, descripción, vida útil, costo referencial y requisitos de "
        "mantenimiento y licencia. Valida unicidad de código. Solo ``administrador``."
    ),
    responses={
        201: {"description": "Tipo de equipo creado.", "model": ApiResponse[TipoEquipoDTO]},
        400: {"description": "Código duplicado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
    },
)
def crear_tipo_equipo(
    data: CrearTipoEquipoDTO,
    service: AbstractTipoEquipoService = Depends(get_tipo_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra un tipo de equipo validando unicidad de código."""
    return ApiResponse.ok(
        service.crear_tipo_equipo(data),
        message="Tipo de equipo registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[TipoEquipoDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar tipos de equipo",
    description=(
        "Lista el catálogo de tipos de equipo con paginación y filtros opcionales "
        "por estado activo y categoría genérica."
    ),
    responses={
        200: {
            "description": "Catálogo paginado de tipos de equipo.",
            "model": ApiResponse[Pagina[TipoEquipoDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_tipos_equipo(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    solo_activos: bool = Query(default=False, description="Solo tipos activos."),
    categoria: Optional[CategoriaTipoEquipo] = Query(
        default=None, description="Filtrar por categoría genérica."
    ),
    service: AbstractTipoEquipoService = Depends(get_tipo_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista el catálogo paginado con filtros opcionales."""
    return ApiResponse.ok(
        service.listar_tipos_equipo(paginacion, solo_activos, categoria),
        message="Catálogo de tipos de equipo obtenido correctamente.",
    )


@router.get(
    "/{tipo_equipo_id}",
    response_model=ApiResponse[TipoEquipoDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener tipo de equipo por ID",
    description="Devuelve un tipo de equipo del catálogo por su identificador.",
    responses={
        200: {"description": "Tipo de equipo encontrado.", "model": ApiResponse[TipoEquipoDTO]},
        404: {"description": "Tipo de equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_tipo_equipo(
    tipo_equipo_id: int,
    service: AbstractTipoEquipoService = Depends(get_tipo_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene un tipo de equipo por su identificador."""
    return ApiResponse.ok(
        service.obtener_tipo_equipo(tipo_equipo_id),
        message="Tipo de equipo obtenido correctamente.",
    )


@router.put(
    "/{tipo_equipo_id}",
    response_model=ApiResponse[TipoEquipoDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar tipo de equipo",
    description=(
        "Actualiza un tipo de equipo del catálogo. Valida unicidad de código. "
        "Solo ``administrador``."
    ),
    responses={
        200: {"description": "Tipo de equipo actualizado.", "model": ApiResponse[TipoEquipoDTO]},
        400: {"description": "Código duplicado.", "model": ApiResponse[None]},
        404: {"description": "Tipo de equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_tipo_equipo(
    tipo_equipo_id: int,
    data: ActualizarTipoEquipoDTO,
    service: AbstractTipoEquipoService = Depends(get_tipo_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un tipo de equipo del catálogo."""
    return ApiResponse.ok(
        service.actualizar_tipo_equipo(
            tipo_equipo_id, data
        ),
        message="Tipo de equipo actualizado correctamente.",
    )


@router.delete(
    "/{tipo_equipo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar tipo de equipo",
    description=(
        "Elimina un tipo de equipo que no tenga equipos físicos asociados. "
        "Solo ``administrador``."
    ),
    responses={
        204: {"description": "Tipo de equipo eliminado."},
        404: {"description": "Tipo de equipo no encontrado.", "model": ApiResponse[None]},
        409: {
            "description": "Tiene equipos asociados, no se puede eliminar.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_tipo_equipo(
    tipo_equipo_id: int,
    service: AbstractTipoEquipoService = Depends(get_tipo_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un tipo de equipo sin equipos asociados."""
    service.eliminar_tipo_equipo(tipo_equipo_id)

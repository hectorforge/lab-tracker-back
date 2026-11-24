"""Endpoints de gestión de alumnos."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ActualizarAlumnoDTO,
    AlumnoDTO,
    CrearAlumnoDTO,
)
from app.application.interfaces import AbstractAlumnoService
from app.application.services import AlumnoService
from app.domain.entities import EstadoAlumno, Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import AlumnoRepository

router = APIRouter(
    prefix="/alumnos",
    tags=["Gestión de Alumnos"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_alumno_service(
    session: Session = Depends(get_session),
) -> AbstractAlumnoService:
    return AlumnoService(alumno_repo=AlumnoRepository(session))


@router.post(
    "/",
    response_model=ApiResponse[AlumnoDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Crear alumno",
    description=(
        "Registra un alumno con sus datos personales y académicos. "
        "Valida unicidad de código y correo institucional. "
        "Solo accesible para ``administrador``."
    ),
    responses={
        201: {"description": "Alumno creado.", "model": ApiResponse[AlumnoDTO]},
        400: {
            "description": "Código o correo ya registrados.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
    },
)
def crear_alumno(
    data: CrearAlumnoDTO,
    service: AbstractAlumnoService = Depends(get_alumno_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra un alumno validando código y correo únicos."""
    return ApiResponse.ok(
        service.crear_alumno(data),
        message="Alumno registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[AlumnoDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar alumnos",
    description=(
        "Lista alumnos con paginación y filtros opcionales por carrera, estado "
        "y búsqueda de texto. Accesible para roles de lectura."
    ),
    responses={
        200: {
            "description": "Lista paginada de alumnos.",
            "model": ApiResponse[Pagina[AlumnoDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_alumnos(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    carrera: Optional[str] = Query(default=None, description="Filtrar por carrera."),
    estado: Optional[EstadoAlumno] = Query(default=None, description="Filtrar por estado."),
    busqueda: Optional[str] = Query(default=None, description="Búsqueda por nombre, código o correo."),
    service: AbstractAlumnoService = Depends(get_alumno_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista alumnos aplicando filtros y paginación."""
    return ApiResponse.ok(
        service.listar_alumnos(paginacion, carrera, estado, busqueda),
        message="Lista de alumnos obtenida correctamente.",
    )


@router.get(
    "/{alumno_id}",
    response_model=ApiResponse[AlumnoDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener alumno por ID",
    description="Devuelve los datos personales y académicos de un alumno.",
    responses={
        200: {"description": "Alumno encontrado.", "model": ApiResponse[AlumnoDTO]},
        404: {"description": "Alumno no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_alumno(
    alumno_id: int,
    service: AbstractAlumnoService = Depends(get_alumno_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene un alumno por su identificador."""
    return ApiResponse.ok(
        service.obtener_alumno(alumno_id),
        message="Alumno obtenido correctamente.",
    )


@router.put(
    "/{alumno_id}",
    response_model=ApiResponse[AlumnoDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar alumno",
    description=(
        "Actualiza los datos personales y académicos de un alumno. "
        "Valida unicidad de código y correo. Solo ``administrador``."
    ),
    responses={
        200: {"description": "Alumno actualizado.", "model": ApiResponse[AlumnoDTO]},
        400: {
            "description": "Código o correo ya pertenecen a otro alumno.",
            "model": ApiResponse[None],
        },
        404: {"description": "Alumno no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_alumno(
    alumno_id: int,
    data: ActualizarAlumnoDTO,
    service: AbstractAlumnoService = Depends(get_alumno_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un alumno existente."""
    return ApiResponse.ok(
        service.actualizar_alumno(
            alumno_id, data
        ),
        message="Alumno actualizado correctamente.",
    )


@router.delete(
    "/{alumno_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar alumno",
    description=(
        "Elimina un alumno que no tenga matrículas registradas. "
        "Solo ``administrador``."
    ),
    responses={
        204: {"description": "Alumno eliminado."},
        404: {"description": "Alumno no encontrado.", "model": ApiResponse[None]},
        409: {
            "description": "Tiene matrículas registradas, no se puede eliminar.",
            "model": ApiResponse[None],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_alumno(
    alumno_id: int,
    service: AbstractAlumnoService = Depends(get_alumno_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un alumno sin matrículas registradas."""
    service.eliminar_alumno(alumno_id)

"""Endpoints de gestión de equipos (inventario físico)."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, Query, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ActualizarEquipoDTO,
    CrearEquipoDTO,
    EquipoDTO,
)
from app.application.interfaces import AbstractEquipoService
from app.application.services import EquipoService
from app.application.services import CloudinaryService
from app.domain.entities import CategoriaTipoEquipo, Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    EquipoRepository,
    LaboratorioRepository,
    TipoEquipoRepository,
    WorkstationRepository,
)

router = APIRouter(
    prefix="/equipos",
    tags=["Inventario de Equipos"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        409: {"description": "Conflicto de datos"},
    },
)


def get_equipo_service(
    session: Session = Depends(get_session),
) -> AbstractEquipoService:
    return EquipoService(
        equipo_repo=EquipoRepository(session),
        lab_repo=LaboratorioRepository(session),
        ws_repo=WorkstationRepository(session),
        tipo_equipo_repo=TipoEquipoRepository(session),
    )


def get_cloudinary_service() -> CloudinaryService:
    return CloudinaryService()


@router.post(
    "/",
    response_model=ApiResponse[EquipoDTO],
    status_code=status.HTTP_201_CREATED,
    summary="Registrar equipo",
    description=(
        "Registra un equipo físico en el inventario validando laboratorio, "
        "workstation y catálogo de tipos de equipo. Incluye costos, fecha de "
        "adquisición, proveedor, garantía y URL de imagen. Solo ``administrador``."
    ),
    responses={
        201: {"description": "Equipo creado.", "model": ApiResponse[EquipoDTO]},
        400: {"description": "Código duplicado, workstation de otro laboratorio o tipo inválido.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede crear.", "model": ApiResponse[None]},
        404: {
            "description": "Laboratorio, workstation o tipo de equipo no encontrado.",
            "model": ApiResponse[None],
        },
    },
)
def registrar_equipo(
    data: CrearEquipoDTO,
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Registra un equipo validando laboratorio, workstation y catálogo."""
    return ApiResponse.ok(
        service.registrar_equipo(data),
        message="Equipo registrado correctamente.",
        status=status.HTTP_201_CREATED,
    )


@router.get(
    "/",
    response_model=ApiResponse[Pagina[EquipoDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar equipos",
    description=(
        "Lista todo el inventario de equipos físicos con paginación. "
        "Accesible para roles de lectura."
    ),
    responses={
        200: {
            "description": "Lista paginada de equipos.",
            "model": ApiResponse[Pagina[EquipoDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_equipos(
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista equipos paginados."""
    return ApiResponse.ok(
        service.listar_equipos(paginacion),
        message="Lista de equipos obtenida correctamente.",
    )


@router.get(
    "/laboratorio/{lab_id}",
    response_model=ApiResponse[Pagina[EquipoDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar equipos por laboratorio",
    description=(
        "Lista los equipos de un laboratorio específico, con filtro opcional "
        "por categoría genérica (hardware, software, redes, etc.)."
    ),
    responses={
        200: {
            "description": "Equipos del laboratorio.",
            "model": ApiResponse[Pagina[EquipoDTO]],
        },
        404: {"description": "Laboratorio no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_equipos_por_laboratorio(
    lab_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    categoria: Optional[CategoriaTipoEquipo] = Query(
        default=None, description="Filtrar por categoría genérica."
    ),
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista equipos de un laboratorio filtrando por categoría."""
    return ApiResponse.ok(
        service.listar_por_laboratorio(paginacion, lab_id, categoria),
        message="Equipos del laboratorio obtenidos correctamente.",
    )


@router.get(
    "/workstation/{workstation_id}",
    response_model=ApiResponse[Pagina[EquipoDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar equipos por workstation",
    description=(
        "Lista los equipos físicos asignados a una workstation específica."
    ),
    responses={
        200: {
            "description": "Equipos de la workstation.",
            "model": ApiResponse[Pagina[EquipoDTO]],
        },
        404: {"description": "Workstation no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_equipos_por_workstation(
    workstation_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista equipos asignados a una workstation."""
    return ApiResponse.ok(
        service.listar_por_workstation(paginacion, workstation_id),
        message="Equipos de la workstation obtenidos correctamente.",
    )


@router.get(
    "/{equipo_id}",
    response_model=ApiResponse[EquipoDTO],
    status_code=status.HTTP_200_OK,
    summary="Obtener equipo por ID",
    description="Devuelve los detalles de un equipo físico por su identificador.",
    responses={
        200: {"description": "Equipo encontrado.", "model": ApiResponse[EquipoDTO]},
        404: {"description": "Equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def obtener_equipo(
    equipo_id: int,
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Obtiene un equipo por su identificador."""
    return ApiResponse.ok(
        service.obtener_equipo(equipo_id), message="Equipo obtenido correctamente."
    )


@router.put(
    "/{equipo_id}",
    response_model=ApiResponse[EquipoDTO],
    status_code=status.HTTP_200_OK,
    summary="Actualizar equipo",
    description=(
        "Actualiza los datos de un equipo existente, incluyendo estado, costos, "
        "proveedor, garantía y URL de imagen. Valida consistencia de catálogo. "
        "Solo ``administrador``."
    ),
    responses={
        200: {"description": "Equipo actualizado.", "model": ApiResponse[EquipoDTO]},
        400: {"description": "Código duplicado o tipo/categoría inconsistente.", "model": ApiResponse[None]},
        404: {"description": "Equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede actualizar.", "model": ApiResponse[None]},
    },
)
def actualizar_equipo(
    equipo_id: int,
    data: ActualizarEquipoDTO,
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Actualiza un equipo existente."""
    return ApiResponse.ok(
        service.actualizar_equipo(
            equipo_id, data
        ),
        message="Equipo actualizado correctamente.",
    )


@router.delete(
    "/{equipo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar equipo",
    description="Elimina un equipo físico del inventario. Solo ``administrador``.",
    responses={
        204: {"description": "Equipo eliminado."},
        404: {"description": "Equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_equipo(
    equipo_id: int,
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un equipo del inventario."""
    service.eliminar_equipo(equipo_id)


@router.post(
    "/subir-imagen",
    response_model=ApiResponse[str],
    status_code=status.HTTP_200_OK,
    summary="Subir imagen a Cloudinary",
    description="Sube una imagen a Cloudinary y devuelve la URL segura (https://) para almacenar en el equipo.",
    responses={
        200: {
            "description": "Imagen subida y URL retornada.",
            "model": ApiResponse[str],
        },
        400: {"description": "Error en la subida a Cloudinary.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede subir imágenes.", "model": ApiResponse[None]},
    },
)
def subir_imagen_cloudinary(
    file: UploadFile = File(
        ...,
        description="Archivo de imagen (jpg, png, webp, etc.) a subir.",
    ),
    cloudinary_service: CloudinaryService = Depends(get_cloudinary_service),
    _: Usuario = Depends(requiere_admin),
):
    """Sube una imagen a Cloudinary y retorna su URL segura."""
    # Leer el contenido del archivo en bytes
    file_bytes = file.file.read()
    if not file_bytes:
        return ApiResponse.error(
            message="El archivo está vacío.",
            code=status.HTTP_400_BAD_REQUEST,
        )

    # Subir a Cloudinary carpeta "equipos"
    result = cloudinary_service.upload_from_bytes(
        file_bytes=file_bytes,
        folder="equipos",
        public_id=f"equipo_{file.filename.rsplit('.', 1)[0]}",
        transformation={
            "folder": "equipos",
            "format": file.filename.rsplit(".", 1)[1].lower()
            if "." in file.filename
            else "png",
        },
    )

    return ApiResponse.ok(
        result["url"],
        message="Imagen subida a Cloudinary correctamente.",
    )


@router.delete(
    "/{equipo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar equipo",
    description="Elimina un equipo físico del inventario. Solo ``administrador``.",
    responses={
        204: {"description": "Equipo eliminado."},
        404: {"description": "Equipo no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_equipo(
    equipo_id: int,
    service: AbstractEquipoService = Depends(get_equipo_service),
    _: Usuario = Depends(requiere_admin),
):
    """Elimina un equipo del inventario."""
    service.eliminar_equipo(equipo_id)

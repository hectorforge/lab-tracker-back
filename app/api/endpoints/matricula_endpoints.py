"""Endpoints de matrículas y carga masiva desde Excel."""

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlmodel import Session

from app.api import ApiResponse
from app.api.pagination import Pagina, ParametrosPaginacion, get_paginacion
from app.api.security import requiere_admin, requiere_lectura
from app.application.dtos import (
    ColumnaPlantillaDTO,
    MatriculaDTO,
    ResultadoCargaMatriculaDTO,
)
from app.application.interfaces import AbstractMatriculaService
from app.application.services import MatriculaService
from app.domain.entities import Usuario
from app.infrastructure.database import get_session
from app.infrastructure.repositories import (
    AlumnoRepository,
    HorarioRepository,
    MatriculaRepository,
)

router = APIRouter(
    prefix="/matriculas",
    tags=["Matrículas y Carga Masiva"],
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "Sin permisos"},
        404: {"description": "Recurso no encontrado"},
        400: {"description": "Archivo inválido o columnas faltantes"},
    },
)


def get_matricula_service(
    session: Session = Depends(get_session),
) -> AbstractMatriculaService:
    return MatriculaService(
        session=session,
        horario_repo=HorarioRepository(session),
        alumno_repo=AlumnoRepository(session),
        matricula_repo=MatriculaRepository(session),
    )


@router.post(
    "/carga-excel",
    response_model=ApiResponse[ResultadoCargaMatriculaDTO],
    status_code=status.HTTP_200_OK,
    summary="Carga masiva de matriculados desde Excel",
    description=(
        "Procesa un archivo ``.xlsx`` con la lista de alumnos matriculados y los "
        "asocia únicamente al ``horario_id`` indicado. "
        "Valida que el horario exista y esté activo, que las columnas requeridas "
        "estén presentes, que no haya duplicados dentro del archivo ni alumnos ya "
        "matriculados en ese horario. "
        "Por defecto es atómico: cualquier error cancela toda la carga. "
        "Con ``permitir_parciales=true`` se insertan solo las filas válidas. "
        "Solo ``administrador``."
    ),
    responses={
        200: {
            "description": "Procesamiento finalizado con reporte de filas.",
            "model": ApiResponse[ResultadoCargaMatriculaDTO],
        },
        400: {
            "description": "Columnas faltantes, extensión inválida o errores por fila.",
            "model": ApiResponse[ResultadoCargaMatriculaDTO],
        },
        404: {"description": "Horario no encontrado o inactivo.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede cargar masivamente.", "model": ApiResponse[None]},
        500: {
            "description": "Error crítico de persistencia con rollback.",
            "model": ApiResponse[None],
        },
    },
)
def cargar_matriculas_desde_excel(
    horario_id: int = Form(..., description="ID del horario/turno destino."),
    permitir_parciales: bool = Form(
        False,
        description=(
            "Si es false (por defecto), cualquier fila con error cancela toda la carga. "
            "Si es true, se insertan solo las filas válidas y se reportan las inválidas."
        ),
    ),
    archivo: UploadFile = File(
        ..., description="Archivo .xlsx con los matriculados."
    ),
    service: AbstractMatriculaService = Depends(get_matricula_service),
    _: Usuario = Depends(requiere_admin),
):
    """Procesa un .xlsx y matricula alumnos únicamente en el horario indicado."""
    return ApiResponse.ok(
        service.cargar_matriculas_desde_excel(
            horario_id=horario_id,
            archivo=archivo.file,
            nombre_archivo=archivo.filename or "",
            permitir_parciales=permitir_parciales,
        ),
        message="Procesamiento del archivo finalizado.",
    )


@router.get(
    "/plantilla",
    response_model=ApiResponse[list[ColumnaPlantillaDTO]],
    status_code=status.HTTP_200_OK,
    summary="Columnas de la plantilla Excel",
    description=(
        "Devuelve las columnas requeridas y opcionales del archivo Excel para la "
        "carga masiva de matriculados, incluyendo descripciones y alias aceptados."
    ),
    responses={
        200: {
            "description": "Lista de columnas de la plantilla.",
            "model": ApiResponse[list[ColumnaPlantillaDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def columnas_plantilla(
    service: AbstractMatriculaService = Depends(get_matricula_service),
):
    """Devuelve la plantilla de columnas para el Excel de matrículas."""
    return ApiResponse.ok(
        service.columnas_plantilla(),
        message="Plantilla de columnas obtenida correctamente.",
    )


@router.get(
    "/horario/{horario_id}",
    response_model=ApiResponse[Pagina[MatriculaDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar matrículas por horario",
    description=(
        "Lista paginadamente los alumnos matriculados en un turno específico, "
        "incluyendo los datos del alumno."
    ),
    responses={
        200: {
            "description": "Matrículas del horario paginadas.",
            "model": ApiResponse[Pagina[MatriculaDTO]],
        },
        404: {"description": "Horario no encontrado.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_matriculas_por_horario(
    horario_id: int,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractMatriculaService = Depends(get_matricula_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista matrículas de un horario con datos del alumno."""
    return ApiResponse.ok(
        service.listar_matriculas_por_horario(paginacion, horario_id),
        message="Matrículas del horario obtenidas correctamente.",
    )


@router.delete(
    "/{matricula_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar matrícula",
    description="Da de baja una matrícula existente. Solo ``administrador``.",
    responses={
        204: {"description": "Matrícula eliminada."},
        404: {"description": "Matrícula no encontrada.", "model": ApiResponse[None]},
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Solo administrador puede eliminar.", "model": ApiResponse[None]},
    },
)
def eliminar_matricula(
    matricula_id: int,
    service: AbstractMatriculaService = Depends(get_matricula_service),
    _: Usuario = Depends(requiere_admin),
):
    """Da de baja una matrícula existente."""
    service.eliminar_matricula(matricula_id)


@router.get(
    "/por-docente/{docente}",
    response_model=ApiResponse[Pagina[MatriculaDTO]],
    status_code=status.HTTP_200_OK,
    summary="Listar alumnos por docente",
    description=(
        "Lista los alumnos matriculados en los horarios impartidos por un docente "
        "específico. Filtra por el nombre del docente responsable del horario."
    ),
    responses={
        200: {
            "description": "Alumnos del docente paginados.",
            "model": ApiResponse[Pagina[MatriculaDTO]],
        },
        401: {"description": "No autenticado.", "model": ApiResponse[None]},
        403: {"description": "Sin permisos de lectura.", "model": ApiResponse[None]},
    },
)
def listar_alumnos_por_docente(
    docente: str,
    paginacion: ParametrosPaginacion = Depends(get_paginacion),
    service: AbstractMatriculaService = Depends(get_matricula_service),
    _: Usuario = Depends(requiere_lectura),
):
    """Lista alumnos matriculados en horarios de un docente."""
    return ApiResponse.ok(
        service.listar_matriculas_por_docente(paginacion, docente),
        message="Alumnos del docente obtenidos correctamente.",
    )

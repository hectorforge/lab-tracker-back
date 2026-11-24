"""Contrato de la capa de aplicación para la generación de reportes."""

from abc import ABC, abstractmethod
from typing import BinaryIO

from app.application.dtos import (
    DatosReporteEquiposDTO,
    DatosReporteHorariosDTO,
    DatosReporteIncidenciasDTO,
    DatosReporteLaboratoriosDTO,
    DatosReporteMatriculasDTO,
    ParametrosReporteDTO,
    ResultadoReporteDTO,
)


class AbstractReporteService(ABC):
    """Operaciones de negocio para generar reportes institucionales."""

    @abstractmethod
    def reporte_equipos(
        self, paginacion: ParametrosReporteDTO
    ) -> ResultadoReporteDTO:
        """Genera un reporte de estado y detalle de equipos.

        Args:
            paginacion (ParametrosReporteDTO): Filtros y formato de salida.

        Returns:
            ResultadoReporteDTO: Metadatos del reporte generado.

        Raises:
            ReportGenerationException: Si ocurre un error al generar el archivo.
            FormatoReporteNoSoportadoException: Si el formato no es válido.
        """
        pass

    @abstractmethod
    def reporte_incidencias(
        self, paginacion: ParametrosReporteDTO
    ) -> ResultadoReporteDTO:
        """Genera un reporte de estado e historial de incidencias.

        Args:
            paginacion (ParametrosReporteDTO): Filtros y formato de salida.

        Returns:
            ResultadoReporteDTO: Metadatos del reporte generado.
        """
        pass

    @abstractmethod
    def reporte_horarios(
        self, paginacion: ParametrosReporteDTO
    ) -> ResultadoReporteDTO:
        """Genera un reporte de horarios, asignaciones y uso de laboratorios.

        Args:
            paginacion (ParametrosReporteDTO): Filtros y formato de salida.

        Returns:
            ResultadoReporteDTO: Metadatos del reporte generado.
        """
        pass

    @abstractmethod
    def reporte_matriculas(
        self, paginacion: ParametrosReporteDTO
    ) -> ResultadoReporteDTO:
        """Genera un reporte de matrículas por alumno y horario.

        Args:
            paginacion (ParametrosReporteDTO): Filtros y formato de salida.

        Returns:
            ResultadoReporteDTO: Metadatos del reporte generado.
        """
        pass

    @abstractmethod
    def reporte_laboratorios(
        self, paginacion: ParametrosReporteDTO
    ) -> ResultadoReporteDTO:
        """Genera un reporte de estado de laboratorios.

        Args:
            paginacion (ParametrosReporteDTO): Filtros y formato de salida.

        Returns:
            ResultadoReporteDTO: Metadatos del reporte generado.
        """
        pass

    @abstractmethod
    def descargar_reporte(self, nombre_archivo: str) -> BinaryIO:
        """Devuelve el archivo de reporte generado para descarga.

        Args:
            nombre_archivo (str): Nombre del archivo en el servidor.

        Returns:
            BinaryIO: Flujo binario del archivo.
        """
        pass

"""Servicio de generación de reportes institucionales (Excel y PDF)."""

import os
import uuid
from datetime import datetime
from typing import BinaryIO

from app.api.pagination import ParametrosPaginacion
from app.application.dtos import (
    DatosReporteEquiposDTO,
    DatosReporteHorariosDTO,
    DatosReporteIncidenciasDTO,
    DatosReporteLaboratoriosDTO,
    DatosReporteMatriculasDTO,
    ParametrosReporteDTO,
    ResultadoReporteDTO,
)
from app.application.interfaces import AbstractReporteService
from app.application.services.report_exporters import ReportDocument, formato_fecha, obtener_exportador
from app.domain.exceptions import NotFoundException
from app.infrastructure.database.config import settings
from app.infrastructure.repositories import (
    AlumnoRepository,
    EquipoRepository,
    HorarioRepository,
    IncidenteRepository,
    LaboratorioRepository,
    MatriculaRepository,
)

REPORTES_DIR = settings.REPORTES_PATH or "./reportes"


def _nombre_archivo(tipo: str, extension: str) -> str:
    return f"reporte_{tipo}_{uuid.uuid4().hex[:8]}.{extension}"


class ReporteService(AbstractReporteService):
    def __init__(
        self,
        equipo_repo: EquipoRepository,
        laboratorio_repo: LaboratorioRepository,
        horario_repo: HorarioRepository,
        alumno_repo: AlumnoRepository,
        matricula_repo: MatriculaRepository,
        incidente_repo: IncidenteRepository,
    ):
        self.equipo_repo = equipo_repo
        self.laboratorio_repo = laboratorio_repo
        self.horario_repo = horario_repo
        self.alumno_repo = alumno_repo
        self.matricula_repo = matricula_repo
        self.incidente_repo = incidente_repo

    def _paginacion_reporte(self) -> ParametrosPaginacion:
        # Reportes exportan el conjunto filtrado completo (sin paginación de UI).
        return ParametrosPaginacion(pagina=1, tamano_pagina=10000)

    def _generar(self, tipo: str, formato: str, document: ReportDocument) -> ResultadoReporteDTO:
        exportador = obtener_exportador(formato)
        document = ReportDocument(
            nombre_archivo=_nombre_archivo(tipo, exportador.extension),
            titulo=document.titulo,
            subtitulo=document.subtitulo,
            encabezados=document.encabezados,
            filas=document.filas,
            anchos_excel=document.anchos_excel,
            total_label=document.total_label,
        )
        exportador.export(document, REPORTES_DIR)
        return ResultadoReporteDTO(
            tipo_reporte=tipo,
            formato=formato,
            total_registros=len(document.filas),
            fecha_generacion=datetime.now(),
            descarga_url=f"/reportes/descargar/{document.nombre_archivo}",
            archivo_nombre=document.nombre_archivo,
        )

    # ------------------------------------------------------------------
    # Equipos
    # ------------------------------------------------------------------
    def reporte_equipos(self, paginacion: ParametrosReporteDTO) -> ResultadoReporteDTO:
        params = self._paginacion_reporte()
        pagina = self.equipo_repo.listar(
            params,
            laboratorio_id=paginacion.laboratorio_id,
            categoria=None,
        )
        datos = [
            DatosReporteEquiposDTO(
                codigo_patrimonial=e.codigo_patrimonial,
                categoria=e.categoria.value,
                marca=e.marca,
                modelo=e.modelo,
                numero_serie=e.numero_serie,
                estado=e.estado.value,
                laboratorio=e.laboratorio.nombre if e.laboratorio else "",
                trabajo_en=e.workstation.codigo if e.workstation else None,
                costo_estimado=e.costo_estimado,
                fecha_adquisicion=e.fecha_adquisicion,
                proveedor=e.proveedor,
            )
            for e in pagina.items
        ]

        encabezados = [
            "Código Patrimonial", "Categoría", "Marca", "Modelo", "Número de Serie",
            "Estado", "Laboratorio", "Workstation", "Costo Estimado", "Fecha Adquisición", "Proveedor",
        ]
        filas = [
            [
                d.codigo_patrimonial, d.categoria, d.marca, d.modelo, d.numero_serie or "",
                d.estado, d.laboratorio, d.trabajo_en or "",
                f"{d.costo_estimado:.2f}" if d.costo_estimado is not None else "",
                formato_fecha(d.fecha_adquisicion), d.proveedor or "",
            ]
            for d in datos
        ]
        return self._generar(
            "equipos",
            paginacion.formato,
            ReportDocument(
                nombre_archivo="",
                titulo="Reporte de Equipos - Inventario Laboratorios Tecnológicos",
                subtitulo=f"Total equipos: {len(filas)}",
                encabezados=encabezados,
                filas=filas,
                anchos_excel={"A": 18, "B": 14, "C": 14, "D": 18, "E": 18, "F": 14, "G": 20, "H": 14, "I": 14, "J": 16, "K": 20},
                total_label=f"Total de registros: {len(filas)}",
            ),
        )

    # ------------------------------------------------------------------
    # Incidencias
    # ------------------------------------------------------------------
    def reporte_incidencias(self, paginacion: ParametrosReporteDTO) -> ResultadoReporteDTO:
        params = self._paginacion_reporte()
        pagina = self.incidente_repo.listar(
            params,
            solo_pendientes=False,
            equipo_id=paginacion.equipo_id,
            workstation_id=None,
        )
        datos = [
            DatosReporteIncidenciasDTO(
                id=inc.id,
                codigo=f"INC-{inc.id:04d}",
                descripcion=inc.descripcion[:80] + ("..." if len(inc.descripcion) > 80 else ""),
                prioridad=inc.prioridad.value,
                estado=inc.estado.value,
                fecha_reporte=inc.fecha_reporte,
                fecha_resolucion=inc.fecha_resolucion,
                reportado_por=inc.reportado_por,
                equipo=inc.equipo.codigo_patrimonial if inc.equipo else None,
                workstation=inc.workstation.codigo if inc.workstation else None,
            )
            for inc in pagina.items
        ]

        encabezados = [
            "ID", "Código", "Descripción", "Prioridad", "Estado",
            "Fecha Reporte", "Fecha Resolución", "Reportado Por", "Equipo", "Workstation",
        ]
        filas = [
            [
                d.id, d.codigo, d.descripcion, d.prioridad, d.estado,
                formato_fecha(d.fecha_reporte), formato_fecha(d.fecha_resolucion),
                d.reportado_por, d.equipo or "", d.workstation or "",
            ]
            for d in datos
        ]
        return self._generar(
            "incidencias",
            paginacion.formato,
            ReportDocument(
                nombre_archivo="",
                titulo="Reporte de Incidencias - Laboratorios Tecnológicos",
                subtitulo=f"Total incidencias: {len(filas)}",
                encabezados=encabezados,
                filas=filas,
                anchos_excel={"A": 6, "B": 10, "C": 45, "D": 12, "E": 14, "F": 16, "G": 16, "H": 22, "I": 18, "J": 14},
                total_label=f"Total de registros: {len(filas)}",
            ),
        )

    # ------------------------------------------------------------------
    # Horarios
    # ------------------------------------------------------------------
    def reporte_horarios(self, paginacion: ParametrosReporteDTO) -> ResultadoReporteDTO:
        params = self._paginacion_reporte()
        pagina = self.horario_repo.listar_desde(
            params,
            laboratorio_id=paginacion.laboratorio_id,
            fecha_desde=paginacion.fecha_desde,
            estado=None,
            docente=paginacion.docente,
        )
        datos = [
            DatosReporteHorariosDTO(
                id=h.id,
                nombre_turno=h.nombre_turno,
                docente_responsable=h.docente_responsable,
                fecha=h.fecha,
                hora_inicio=str(h.hora_inicio),
                hora_fin=str(h.hora_fin),
                estado=h.estado.value,
                laboratorio=h.laboratorio.nombre if h.laboratorio else "",
                cantidad_asignaciones=len(h.asignaciones) if h.asignaciones else 0,
            )
            for h in pagina.items
        ]

        encabezados = [
            "ID", "Turno", "Docente Responsable", "Fecha", "Hora Inicio",
            "Hora Fin", "Estado", "Laboratorio", "Cantidad Asignaciones",
        ]
        filas = [
            [
                d.id, d.nombre_turno, d.docente_responsable, formato_fecha(d.fecha),
                d.hora_inicio, d.hora_fin, d.estado, d.laboratorio, d.cantidad_asignaciones,
            ]
            for d in datos
        ]
        return self._generar(
            "horarios",
            paginacion.formato,
            ReportDocument(
                nombre_archivo="",
                titulo="Reporte de Horarios y Asignaciones - Laboratorios Tecnológicos",
                subtitulo=f"Total horarios: {len(filas)}",
                encabezados=encabezados,
                filas=filas,
                anchos_excel={"A": 6, "B": 22, "C": 24, "D": 14, "E": 12, "F": 12, "G": 14, "H": 24, "I": 16},
                total_label=f"Total de registros: {len(filas)}",
            ),
        )

    # ------------------------------------------------------------------
    # Matrículas
    # ------------------------------------------------------------------
    def reporte_matriculas(self, paginacion: ParametrosReporteDTO) -> ResultadoReporteDTO:
        params = self._paginacion_reporte()
        # El filtro correcto es por horario_id (no laboratorio_id).
        pagina = self.matricula_repo.listar(params, horario_id=paginacion.horario_id)
        datos = [
            DatosReporteMatriculasDTO(
                id=m.id,
                codigo_alumno=m.alumno.codigo if m.alumno else "",
                nombres_alumno=m.alumno.nombres if m.alumno else "",
                apellidos_alumno=m.alumno.apellidos if m.alumno else "",
                carrera=m.alumno.carrera if m.alumno else "",
                horario_turno=m.horario.nombre_turno if m.horario else "",
                fecha_matricula=m.fecha_matricula,
                estado=m.estado.value,
            )
            for m in pagina.items
        ]

        encabezados = [
            "ID", "Código Alumno", "Nombres", "Apellidos", "Carrera",
            "Horario / Turno", "Fecha Matrícula", "Estado",
        ]
        filas = [
            [
                d.id, d.codigo_alumno, d.nombres_alumno, d.apellidos_alumno, d.carrera,
                d.horario_turno, formato_fecha(d.fecha_matricula), d.estado,
            ]
            for d in datos
        ]
        return self._generar(
            "matriculas",
            paginacion.formato,
            ReportDocument(
                nombre_archivo="",
                titulo="Reporte de Matrículas por Alumno y Horario - Laboratorios Tecnológicos",
                subtitulo=f"Total matrículas: {len(filas)}",
                encabezados=encabezados,
                filas=filas,
                anchos_excel={"A": 6, "B": 14, "C": 20, "D": 20, "E": 24, "F": 24, "G": 18, "H": 14},
                total_label=f"Total de registros: {len(filas)}",
            ),
        )

    # ------------------------------------------------------------------
    # Laboratorios
    # ------------------------------------------------------------------
    def reporte_laboratorios(self, paginacion: ParametrosReporteDTO) -> ResultadoReporteDTO:
        params = self._paginacion_reporte()
        pagina = self.laboratorio_repo.listar(params, solo_disponibles=False)
        datos = [
            DatosReporteLaboratoriosDTO(
                codigo=l.codigo,
                nombre=l.nombre,
                ubicacion=l.ubicacion,
                capacidad_workstations=l.capacidad_workstations,
                estado=l.estado.value,
                url_imagen=l.url_imagen,
            )
            for l in pagina.items
        ]

        encabezados = ["Código", "Nombre", "Ubicación", "Capacidad Workstations", "Estado", "URL Imagen"]
        filas = [
            [d.codigo, d.nombre, d.ubicacion, d.capacidad_workstations, d.estado, d.url_imagen or ""]
            for d in datos
        ]
        return self._generar(
            "laboratorios",
            paginacion.formato,
            ReportDocument(
                nombre_archivo="",
                titulo="Reporte de Laboratorios - Laboratorios Tecnológicos",
                subtitulo=f"Total laboratorios: {len(filas)}",
                encabezados=encabezados,
                filas=filas,
                anchos_excel={"A": 14, "B": 24, "C": 20, "D": 22, "E": 14, "F": 30},
                total_label=f"Total de registros: {len(filas)}",
            ),
        )

    def descargar_reporte(self, nombre_archivo: str) -> BinaryIO:
        ruta = os.path.join(REPORTES_DIR, nombre_archivo)
        if not os.path.exists(ruta):
            raise NotFoundException(f"El reporte '{nombre_archivo}' no existe.")
        return open(ruta, "rb")

"""Estrategias de exportación para reportes (Strategy).

Permite agregar nuevos formatos sin modificar la lógica de construcción de datos.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
import os
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.exceptions import FormatoReporteNoSoportadoException


COLOR_ENCABEZADO = "1F4E79"
COLOR_FILA_ALTERNA = "DCE6F1"
COLOR_TOTALES = "FFF2CC"


def formato_fecha(valor: Any) -> str:
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    return "" if valor is None else str(valor)


@dataclass(frozen=True)
class ReportDocument:
    nombre_archivo: str
    titulo: str
    subtitulo: str
    encabezados: list[str]
    filas: list[list[Any]]
    anchos_excel: dict[str, int]
    total_label: str | None = None


class ReportExporter(ABC):
    """Estrategia de exportación de reportes."""

    extension: str
    media_type: str

    @abstractmethod
    def export(self, document: ReportDocument, output_dir: str) -> str:
        """Genera el archivo y devuelve la ruta absoluta/relativa creada."""


class ExcelReportExporter(ReportExporter):
    extension = "xlsx"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def export(self, document: ReportDocument, output_dir: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        ruta = os.path.join(output_dir, document.nombre_archivo)
        wb = Workbook()
        ws = wb.active
        ws.title = "Reporte"

        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(document.encabezados))
        celda_titulo = ws.cell(row=1, column=1, value=document.titulo)
        celda_titulo.font = Font(bold=True, size=14, color="1F4E79")
        celda_titulo.alignment = Alignment(horizontal="left", vertical="center")

        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(document.encabezados))
        celda_sub = ws.cell(
            row=2,
            column=1,
            value=f"Generado el: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  {document.subtitulo}",
        )
        celda_sub.font = Font(italic=True, size=9, color="555555")

        fila_enc = 4
        for col, nombre in enumerate(document.encabezados, start=1):
            ws.cell(row=fila_enc, column=col, value=nombre)
        self._estilo_encabezado(ws, fila_enc, len(document.encabezados))

        fila_ini = fila_enc + 1
        for i, fila_datos in enumerate(document.filas):
            for col, valor in enumerate(fila_datos, start=1):
                ws.cell(row=fila_ini + i, column=col, value=valor)
        self._estilo_datos(ws, fila_ini, len(document.filas), len(document.encabezados))

        if document.total_label:
            fila_total = fila_ini + len(document.filas)
            ws.cell(row=fila_total, column=1, value=document.total_label)
            for col in range(2, len(document.encabezados) + 1):
                c = ws.cell(row=fila_total, column=col)
                c.fill = PatternFill(start_color=COLOR_TOTALES, end_color=COLOR_TOTALES, fill_type="solid")
                c.font = Font(bold=True, size=10)
                c.alignment = Alignment(horizontal="right")

        for col_letra, ancho in document.anchos_excel.items():
            ws.column_dimensions[col_letra].width = ancho

        wb.save(ruta)
        return ruta

    @staticmethod
    def _estilo_encabezado(ws, fila: int, columnas: int) -> None:
        relleno = PatternFill(start_color=COLOR_ENCABEZADO, end_color=COLOR_ENCABEZADO, fill_type="solid")
        fuente = Font(color="FFFFFF", bold=True, size=11)
        alineacion = Alignment(horizontal="center", vertical="center", wrap_text=True)
        borde = Border(
            left=Side(style="thin", color="BFBFBF"),
            right=Side(style="thin", color="BFBFBF"),
            top=Side(style="thin", color="BFBFBF"),
            bottom=Side(style="thin", color="BFBFBF"),
        )
        for col in range(1, columnas + 1):
            celda = ws.cell(row=fila, column=col)
            celda.fill = relleno
            celda.font = fuente
            celda.alignment = alineacion
            celda.border = borde

    @staticmethod
    def _estilo_datos(ws, fila_inicial: int, filas: int, columnas: int) -> None:
        borde = Border(
            left=Side(style="thin", color="BFBFBF"),
            right=Side(style="thin", color="BFBFBF"),
            top=Side(style="thin", color="BFBFBF"),
            bottom=Side(style="thin", color="BFBFBF"),
        )
        for i in range(filas):
            fila = fila_inicial + i
            for col in range(1, columnas + 1):
                celda = ws.cell(row=fila, column=col)
                celda.border = borde
                if i % 2 == 1:
                    celda.fill = PatternFill(
                        start_color=COLOR_FILA_ALTERNA,
                        end_color=COLOR_FILA_ALTERNA,
                        fill_type="solid",
                    )


class PdfReportExporter(ReportExporter):
    extension = "pdf"
    media_type = "application/pdf"

    def export(self, document: ReportDocument, output_dir: str) -> str:
        os.makedirs(output_dir, exist_ok=True)
        ruta = os.path.join(output_dir, document.nombre_archivo)
        doc = SimpleDocTemplate(
            ruta,
            pagesize=landscape(A4),
            leftMargin=10 * mm,
            rightMargin=10 * mm,
            topMargin=12 * mm,
            bottomMargin=10 * mm,
            title=document.titulo,
        )
        estilos = getSampleStyleSheet()
        estilo_titulo = estilos["Heading1"]
        estilo_titulo.textColor = colors.HexColor("#1F4E79")
        estilo_sub = estilos["Normal"]
        estilo_sub.fontSize = 8
        estilo_sub.textColor = colors.HexColor("#555555")

        elementos = [
            Paragraph(document.titulo, estilo_titulo),
            Paragraph(
                f"Generado el: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  {document.subtitulo}",
                estilo_sub,
            ),
            Spacer(1, 6 * mm),
        ]
        datos = [document.encabezados] + document.filas
        tabla = Table(datos, repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 7),
                    ("FONTSIZE", (0, 1), (-1, -1), 7),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#DCE6F1")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        elementos.append(tabla)
        doc.build(elementos)
        return ruta


def obtener_exportador(formato: str) -> ReportExporter:
    formato_normalizado = (formato or "").strip().lower()
    estrategias: dict[str, ReportExporter] = {
        "excel": ExcelReportExporter(),
        "pdf": PdfReportExporter(),
    }
    estrategia = estrategias.get(formato_normalizado)
    if not estrategia:
        raise FormatoReporteNoSoportadoException(formato)
    return estrategia

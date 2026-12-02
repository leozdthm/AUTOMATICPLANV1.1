"""
core/excel_exporter.py
Genera el archivo Excel final con Resumen (formato oficial), Bidding Schedule y Breakdown.
"""

from copy import copy
import logging

from openpyxl import Workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime
from os import path

# template manager
from core.excel_template_manager import copy_sheet_from_template

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------
# Estilos generales (para Bidding Schedule y Breakdown)
# ---------------------------------------------------------------------

FONT_TITLE   = Font(name="Arial", size=16, bold=True, color="1A237E")
FONT_SUBTLE  = Font(name="Arial", size=10, color="666666")
FONT_HEADER  = Font(name="Arial", size=11, bold=True, color="FFFFFF")
FONT_SECTION = Font(name="Arial", size=12, bold=True, color="1A237E")
FONT_NORMAL  = Font(name="Arial", size=10)
FONT_BOLD    = Font(name="Arial", size=10, bold=True)
FONT_TOTAL   = Font(name="Arial", size=11, bold=True, color="1A237E")

FILL_HEADER  = PatternFill("solid", fgColor="1E88E5")
FILL_SECTION = PatternFill("solid", fgColor="E3F2FD")
FILL_TOTAL   = PatternFill("solid", fgColor="FFF9C4")

THIN = Side(style="thin", color="CCCCCC")
BORDER_ALL = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT   = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_RIGHT  = Alignment(horizontal="right", vertical="center")

CURRENCY_FMT = '$#,##0.00;($#,##0.00)'
NUMBER_FMT   = '#,##0.00'
PCT_FMT      = '0.0%'


# ---------------------------------------------------------------------
# Estilos para el Resumen (formato oficial blanco y negro)
# ---------------------------------------------------------------------

COURIER = "Courier New"

THIN_BK  = Side(style="thin",   color="000000")
MED_BK   = Side(style="medium", color="000000")
BORDER_BK_ALL  = Border(left=THIN_BK, right=THIN_BK, top=THIN_BK, bottom=THIN_BK)
BORDER_BK_MED  = Border(left=MED_BK,  right=MED_BK,  top=MED_BK,  bottom=MED_BK)
BORDER_BK_TOP  = Border(top=MED_BK)
BORDER_BK_BOT  = Border(bottom=MED_BK)

FILL_GRAY   = PatternFill("solid", fgColor="D9D9D9")
FILL_WHITE  = PatternFill("solid", fgColor="FFFFFF")

def _bk(row, col, ws):
    """Retorna la celda con borde negro."""
    return ws.cell(row=row, column=col)


# ---------------------------------------------------------------------
# HOJA 1: RESUMEN (formato oficial)
# ---------------------------------------------------------------------

def _build_resumen_oficial(wb, project, calculator, sheet_name="Bidding SCH Client"):
    ws = wb.create_sheet(sheet_name)
    ws.sheet_view.showGridLines = False

    # Anchos de columna (ajustados para apariencia oficial)
    col_widths = [8, 52, 8, 8, 24, 28]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Alto de filas clave
    ws.row_dimensions[1].height = 14
    ws.row_dimensions[2].height = 14
    ws.row_dimensions[3].height = 14
    ws.row_dimensions[5].height = 20

    # ── Fila 1: proyecto izquierda, contrato derecha ──────────────────
    proj_line1 = f"D/B  {project.project_number or ''}  {project.project_name or ''}"
    ws.cell(row=1, column=1, value=proj_line1).font = Font(name=COURIER, size=10)

    contract = getattr(project, "contract_number", "") or "W9127826SA002"
    c = ws.cell(row=1, column=6, value=contract)
    c.font = Font(name=COURIER, size=10)
    c.alignment = Alignment(horizontal="right")

    # ── Fila 2: ubicacion izquierda, orden derecha ───────────────────
    location_line = f"{project.location or 'PANAMA'}"
    ws.cell(row=2, column=1, value=location_line).font = Font(name=COURIER, size=10)

    order_ref = getattr(project, "order_ref", "") or "SBA27001"
    c2 = ws.cell(row=2, column=6, value=order_ref)
    c2.font = Font(name=COURIER, size=10)
    c2.alignment = Alignment(horizontal="right")

    # ── Fila 4: titulo BIDDING SCHEDULE ──────────────────────────────
    ws.merge_cells("A4:F4")
    title_cell = ws.cell(row=4, column=1, value="BIDDING SCHEDULE")
    title_cell.font = Font(name=COURIER, size=12, bold=True)
    title_cell.alignment = Alignment(horizontal="center")
    ws.row_dimensions[4].height = 18

    # ── Fila 5: BIDDER'S NAME ─────────────────────────────────────────
    ws.cell(row=5, column=1, value="BIDDER´S NAME:").font = Font(name=COURIER, size=10)
    ws.merge_cells("C5:F5")
    bidder = ws.cell(row=5, column=3, value=project.client or "SEOBRA S.A.S")
    bidder.font = Font(name=COURIER, size=11, bold=True)
    bidder.alignment = Alignment(horizontal="center")

    # ── Fila 6: encabezados de tabla ─────────────────────────────────
    ws.row_dimensions[6].height = 28
    headers = ["Item No.", "Description.", "Est.\nQty", "Unit", "Unit price", "Estimated Amount"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=6, column=col, value=h)
        cell.font = Font(name=COURIER, size=10, bold=True)
        cell.border = BORDER_BK_ALL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.fill = FILL_WHITE

    # ── Datos: una fila por sección ───────────────────────────────────
    row = 7
    by_bid = project.get_sections_by_bid()
    subtotal_rows = {}  # bid_name -> fila del subtotal

    for bid_name, sections in by_bid.items():
        # Fila de encabezado del Bid Group
        ws.row_dimensions[row].height = 16
        ws.merge_cells(f"A{row}:F{row}")
        c = ws.cell(row=row, column=1, value=bid_name.upper())
        c.font = Font(name=COURIER, size=10, bold=True)
        c.border = BORDER_BK_ALL
        for col in range(1, 7):
            ws.cell(row=row, column=col).border = BORDER_BK_ALL
        row += 1

        section_data_rows = []

        for section in sections:
            items = project.get_items(section["id"])
            st = calculator.calc_section_totals(items)
            total_section = st["total_final"]

            ws.row_dimensions[row].height = 16
            ws.cell(row=row, column=1, value=section["num"]).font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=1).alignment = ALIGN_CENTER
            ws.cell(row=row, column=2, value=section["label"]).font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=3, value=1).font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=3).alignment = ALIGN_CENTER
            ws.cell(row=row, column=4, value="Job").font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=4).alignment = ALIGN_CENTER
            ws.cell(row=row, column=5, value=total_section).font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=5).number_format = '"U$"#,##0.00'
            ws.cell(row=row, column=5).alignment = ALIGN_RIGHT
            ws.cell(row=row, column=6, value=f"=E{row}*C{row}").font = Font(name=COURIER, size=10)
            ws.cell(row=row, column=6).number_format = '"U$"#,##0.00'
            ws.cell(row=row, column=6).alignment = ALIGN_RIGHT

            for col in range(1, 7):
                ws.cell(row=row, column=col).border = BORDER_BK_ALL

            section_data_rows.append(row)
            row += 1

        # Fila de subtotal del Bid Group
        ws.row_dimensions[row].height = 16
        for col in range(1, 7):
            ws.cell(row=row, column=col).fill = FILL_GRAY
            ws.cell(row=row, column=col).border = BORDER_BK_ALL

        ws.merge_cells(f"A{row}:E{row}")
        label_subtotal = f"Total {bid_name}"
        c = ws.cell(row=row, column=1, value=label_subtotal)
        c.font = Font(name=COURIER, size=10, bold=True)
        c.alignment = Alignment(horizontal="right")
        c.fill = FILL_GRAY

        if section_data_rows:
            formula = f"=SUM(F{section_data_rows[0]}:F{section_data_rows[-1]})"
        else:
            formula = "=0"

        total_cell = ws.cell(row=row, column=6, value=formula)
        total_cell.font = Font(name=COURIER, size=10, bold=True)
        total_cell.number_format = '"U$"#,##0.00'
        total_cell.alignment = ALIGN_RIGHT
        total_cell.fill = FILL_GRAY

        subtotal_rows[bid_name] = row
        row += 2  # espacio entre grupos

    # ── Fila total general ────────────────────────────────────────────
    ws.row_dimensions[row].height = 18
    for col in range(1, 7):
        ws.cell(row=row, column=col).border = BORDER_BK_MED

    ws.merge_cells(f"A{row}:E{row}")
    c = ws.cell(row=row, column=1, value="TOTAL BASE BID AND BID OPTIONS")
    c.font = Font(name=COURIER, size=11, bold=True)
    c.alignment = Alignment(horizontal="right")

    refs = "+".join(f"F{r}" for r in subtotal_rows.values())
    grand = ws.cell(row=row, column=6, value=f"={refs}" if refs else "=0")
    grand.font = Font(name=COURIER, size=11, bold=True)
    grand.number_format = '"U$"#,##0.00'
    grand.alignment = ALIGN_RIGHT

    total_row = row
    row += 3

    # ── Firma y fecha ─────────────────────────────────────────────────
    ws.row_dimensions[row].height = 40

    # Linea de firma
    ws.merge_cells(f"A{row}:C{row}")
    sign_line = ws.cell(row=row, column=1, value="")
    ws.cell(row=row+1, column=1).border = Border(top=THIN_BK)
    ws.merge_cells(f"A{row+1}:C{row+1}")
    label_sign = ws.cell(row=row+1, column=1, value="Signature Certification")
    label_sign.font = Font(name=COURIER, size=9)
    label_sign.alignment = Alignment(horizontal="center")

    # Fecha
    today = datetime.today()
    fecha = today.strftime("%B {d}, %Y").format(d=today.day)

    ws.merge_cells(f"E{row}:F{row}")
    date_val = ws.cell(row=row, column=5, value=fecha)
    date_val.font = Font(name=COURIER, size=10, bold=True)
    date_val.alignment = Alignment(horizontal="right")

    ws.merge_cells(f"E{row+1}:F{row+1}")
    date_label = ws.cell(row=row+1, column=5, value="Date of Certification")
    date_label.font = Font(name=COURIER, size=9)
    date_label.alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=5).border = Border(bottom=THIN_BK)

    row += 3

    # ── Texto legal al pie ────────────────────────────────────────────
    legal = (
        "The Offeror´s  signature  above certifies that his/her firm has included all prices for this Task Order\n"
        "Proposal, in order  to arrive at an  overall proposed price for this Task Order"
    )
    ws.merge_cells(f"A{row}:F{row}")
    legal_cell = ws.cell(row=row, column=1, value=legal)
    legal_cell.font = Font(name=COURIER, size=9, bold=True)
    legal_cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[row].height = 32

    return ws


# ---------------------------------------------------------------------
# HOJAS 1-3: plantillas Bidding Schedule
# ---------------------------------------------------------------------

def _build_schedule_template(wb, project, calculator, sheet_name):
    ws = wb.create_sheet(sheet_name)
    ws.sheet_view.showGridLines = True
    widths = [12, 68, 14, 14, 18, 20]
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width

    red = PatternFill("solid", fgColor="FF0000")
    green = PatternFill("solid", fgColor="E2F0D9")
    white = PatternFill("solid", fgColor="FFFFFF")
    thin = Side(style="thin", color="000000")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    bold = Font(name="Arial", size=10, bold=True, color="000000")

    ws.cell(1, 1, f"D/B  {project.project_number or ''} {project.project_name or ''}").font = Font(name="Arial", size=11)
    ws.merge_cells("A2:E2")
    ws.cell(2, 1, f"{project.project_number or ''} {project.project_name or ''} - {project.location or ''}").font = Font(name="Arial", size=10)
    ws.cell(2, 6, project.project_number or "").alignment = ALIGN_RIGHT
    ws.merge_cells("A4:F4")
    ws.cell(4, 1, "BIDDING SCHEDULE").font = Font(name="Arial", size=12, bold=True)
    ws.cell(4, 1).alignment = ALIGN_CENTER
    ws.cell(5, 1, "BIDDER´S NAME:").font = Font(name="Arial", size=10)
    ws.merge_cells("C5:F5")
    ws.cell(5, 3, project.client or "SEOBRA S.A.S").font = Font(name="Arial", size=11, bold=True)
    ws.cell(5, 3).alignment = ALIGN_CENTER

    headers = ["ITEM", "ACTIVITY", "Unit", "Quantity", "Unit Price", "Total Price"]
    for column, value in enumerate(headers, 1):
        cell = ws.cell(7, column, value)
        cell.font = bold
        cell.fill = white
        cell.border = Border(left=Side(style="medium"), right=Side(style="medium"), top=Side(style="medium"), bottom=Side(style="medium"))
        cell.alignment = ALIGN_CENTER

    row = 8
    by_bid = project.get_sections_by_bid()
    for bid_name, sections in by_bid.items():
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        cell = ws.cell(row, 1, bid_name.upper())
        cell.font = bold
        cell.fill = green
        cell.border = border
        for column in range(1, 7):
            ws.cell(row, column).fill = green
            ws.cell(row, column).border = border
        row += 1
        for section in sections:
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
            cell = ws.cell(row, 1, f"{section.get('num', '')}  {section.get('label', '').upper()}")
            cell.font = bold
            cell.fill = green
            for column in range(1, 7):
                ws.cell(row, column).fill = green
                ws.cell(row, column).border = border
            row += 1
            for item_number, item in enumerate(project.get_items(section["id"]), 1):
                values = [
                    f"{section.get('num', '')}{item_number}", item.get("description", ""),
                    item.get("unit", "JOB"), item.get("quantity", 0),
                    item.get("unit_cost", item.get("unit_cost_pdf", 0)),
                    f"=D{row}*E{row}",
                ]
                for column, value in enumerate(values, 1):
                    cell = ws.cell(row, column, value)
                    cell.border = border
                    cell.alignment = ALIGN_LEFT if column == 2 else ALIGN_RIGHT
                    if column in (5, 6):
                        cell.number_format = '"$"#,##0.00'
                    elif column == 4:
                        cell.number_format = '#,##0.00'
                row += 1
    if row == 8:
        row += 1
    ws.cell(row, 5, "TOTAL")
    ws.cell(row, 6, f"=SUM(F8:F{row - 1})")
    for column in range(5, 7):
        ws.cell(row, column).fill = PatternFill("solid", fgColor="FFFF00")
        ws.cell(row, column).font = bold
        ws.cell(row, column).border = border
        ws.cell(row, column).number_format = '"$"#,##0.00'
    return ws


def _build_bidding_schedule(wb, project, calculator):
    return _build_resumen_oficial(wb, project, calculator, "Bidding SCH Real")


def _build_breakdown(wb, project, calculator):
    return _build_schedule_template(wb, project, calculator, "Breakdown")


# ---------------------------------------------------------------------
# HOJA 2: BIDDING SCHEDULE (legacy)
# ---------------------------------------------------------------------

def _build_bidding_schedule_legacy(wb, project, calculator):
    ws = wb.create_sheet("Bidding SCH Real")
    ws.sheet_view.showGridLines = False

    col_widths = [10, 52, 10, 14, 16, 18]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    row = 1
    ws.cell(row=row, column=1, value=f"D/B  {project.project_number or ''} {project.project_name or ''}").font = Font(name=COURIER, size=10)
    ws.cell(row=2, column=1, value=f"{project.project_number or ''} {project.project_name or ''} - {project.location or ''}").font = Font(name=COURIER, size=10)
    ws.merge_cells("A4:F4")
    ws.cell(row=4, column=1, value="BIDDING SCHEDULE").font = Font(name=COURIER, size=12, bold=True)
    ws.cell(row=4, column=1).alignment = ALIGN_CENTER
    ws.cell(row=5, column=1, value="BIDDER´S NAME:").font = Font(name=COURIER, size=10)
    ws.merge_cells("C5:F5")
    ws.cell(row=5, column=3, value=project.client or "SEOBRA S.A.S").font = Font(name=COURIER, size=11, bold=True)
    ws.cell(row=5, column=3).alignment = ALIGN_CENTER
    ws.merge_cells(f"A{row}:F{row}")
    c = ws.cell(row=row, column=1, value="BIDDING SCHEDULE — DETALLE")
    c.font = FONT_TITLE
    c.alignment = ALIGN_LEFT

    info = (f"Proyecto: {project.project_number or '—'}   |   "
            f"{project.project_name or 'Sin nombre'}   |   "
            f"{project.location or '—'}   |   Cliente: {project.client or '—'}")
    ws.merge_cells(f"A2:F2")
    ws.cell(row=2, column=1, value=info).font = FONT_SUBTLE

    fecha = datetime.today().strftime("%d/%m/%Y")
    ws.merge_cells("A3:F3")
    ws.cell(row=3, column=1,
            value=f"Generado: {fecha}   |   AIU: {project.aiu_pct*100:.1f}%   |   "
                  f"Financiacion: {project.fin_pct*100:.0f}% a "
                  f"{project.loan_rate*100:.2f}%/mes x {project.loan_months} meses"
            ).font = FONT_SUBTLE

    row = 5
    headers = ["Item No.", "Descripción", "Unidad", "Cantidad Est.", "Precio Unitario", "Monto Estimado"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_ALL
    row += 1

    by_bid = project.get_sections_by_bid()

    for bid_name, sections in by_bid.items():
        ws.merge_cells(f"A{row}:F{row}")
        c = ws.cell(row=row, column=1, value=bid_name.upper())
        c.font = FONT_SECTION
        c.fill = FILL_SECTION
        for col in range(1, 7):
            ws.cell(row=row, column=col).fill = FILL_SECTION
            ws.cell(row=row, column=col).border = BORDER_ALL
        row += 1

        bid_first = row

        for section in sections:
            items = project.get_items(section["id"])
            if not items:
                continue

            ws.merge_cells(f"A{row}:F{row}")
            ws.cell(row=row, column=1,
                    value=f"  {section['num']}  {section['label']}").font = FONT_BOLD
            row += 1

            for item in items:
                ws.cell(row=row, column=1, value=section["num"])
                ws.cell(row=row, column=2, value=item["description"])
                ws.cell(row=row, column=2).alignment = ALIGN_LEFT
                ws.cell(row=row, column=3, value=item.get("unit", ""))
                ws.cell(row=row, column=3).alignment = ALIGN_CENTER
                ws.cell(row=row, column=4, value=item.get("quantity", 0))
                ws.cell(row=row, column=4).number_format = NUMBER_FMT
                ws.cell(row=row, column=5, value=item.get("unit_cost", 0))
                ws.cell(row=row, column=5).number_format = CURRENCY_FMT
                ws.cell(row=row, column=6, value=f"=D{row}*E{row}")
                ws.cell(row=row, column=6).number_format = CURRENCY_FMT

                for col in range(1, 7):
                    ws.cell(row=row, column=col).font = FONT_NORMAL
                    ws.cell(row=row, column=col).border = BORDER_ALL
                row += 1

        bid_last = row - 1
        ws.merge_cells(f"A{row}:E{row}")
        c = ws.cell(row=row, column=1, value=f"SUBTOTAL {bid_name.upper()}")
        c.font = FONT_TOTAL
        c.fill = FILL_TOTAL
        c.alignment = ALIGN_RIGHT
        ws.cell(row=row, column=6, value=f"=SUM(F{bid_first}:F{bid_last})")
        ws.cell(row=row, column=6).number_format = CURRENCY_FMT
        ws.cell(row=row, column=6).font = FONT_TOTAL
        for col in range(1, 7):
            ws.cell(row=row, column=col).fill = FILL_TOTAL
            ws.cell(row=row, column=col).border = BORDER_ALL
        row += 2

    return ws


# ---------------------------------------------------------------------
# HOJA 3: BREAKDOWN
# ---------------------------------------------------------------------

def _build_breakdown_legacy(wb, project, calculator):
    ws = wb.create_sheet("Breakdown")
    ws.sheet_view.showGridLines = False

    col_widths = [10, 45, 9, 11, 13, 14, 12, 13, 14]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    row = 1
    ws.merge_cells("A1:I1")
    c = ws.cell(row=1, column=1, value="BREAKDOWN DE COSTOS")
    c.font = FONT_TITLE
    c.alignment = ALIGN_LEFT

    info = (f"Proyecto: {project.project_number or '—'}   |   "
            f"{project.project_name or 'Sin nombre'}   |   "
            f"{project.location or '—'}   |   Cliente: {project.client or '—'}")
    ws.merge_cells("A2:I2")
    ws.cell(row=2, column=1, value=info).font = FONT_SUBTLE

    fecha = datetime.today().strftime("%d/%m/%Y")
    ws.merge_cells("A3:I3")
    ws.cell(row=3, column=1,
            value=f"Generado: {fecha}   |   AIU: {project.aiu_pct*100:.1f}%   |   "
                  f"Financiacion: {project.fin_pct*100:.0f}% a "
                  f"{project.loan_rate*100:.2f}%/mes x {project.loan_months} meses"
            ).font = FONT_SUBTLE

    row = 5
    headers = ["Item No.", "Descripción", "Unidad", "Cantidad",
               "C. Unitario", "Costo Directo", "AIU", "Financiación", "Total"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_ALL
    row += 1

    param_row = row
    ws.cell(row=row, column=1, value="Parametros:").font = FONT_BOLD
    ws.cell(row=row, column=2, value="AIU")
    ws.cell(row=row, column=3, value=project.aiu_pct).number_format = PCT_FMT
    ws.cell(row=row, column=4, value="% Financiado")
    ws.cell(row=row, column=5, value=project.fin_pct).number_format = PCT_FMT
    ws.cell(row=row, column=6, value="Tasa/mes")
    ws.cell(row=row, column=7, value=project.loan_rate).number_format = PCT_FMT
    ws.cell(row=row, column=8, value="Meses")
    ws.cell(row=row, column=9, value=project.loan_months)
    row += 2

    aiu_ref    = f"$C${param_row}"
    fin_ref    = f"$E${param_row}"
    rate_ref   = f"$G${param_row}"
    months_ref = f"$I${param_row}"

    section_subtotal_rows = []

    for section in project.sections:
        items = project.get_items(section["id"])
        if not items:
            continue

        ws.merge_cells(f"A{row}:I{row}")
        c = ws.cell(row=row, column=1,
                    value=f"{section['num']}  {section['label']}  ({section['bid']})")
        c.font = FONT_SECTION
        c.fill = FILL_SECTION
        for col in range(1, 10):
            ws.cell(row=row, column=col).fill = FILL_SECTION
            ws.cell(row=row, column=col).border = BORDER_ALL
        row += 1

        section_first = row

        for item in items:
            ws.cell(row=row, column=1, value=section["num"])
            ws.cell(row=row, column=2, value=item["description"])
            ws.cell(row=row, column=2).alignment = ALIGN_LEFT
            ws.cell(row=row, column=3, value=item.get("unit", ""))
            ws.cell(row=row, column=3).alignment = ALIGN_CENTER
            ws.cell(row=row, column=4, value=item.get("quantity", 0))
            ws.cell(row=row, column=4).number_format = NUMBER_FMT
            ws.cell(row=row, column=5, value=item.get("unit_cost", 0))
            ws.cell(row=row, column=5).number_format = CURRENCY_FMT
            ws.cell(row=row, column=6, value=f"=D{row}*E{row}")
            ws.cell(row=row, column=6).number_format = CURRENCY_FMT
            ws.cell(row=row, column=7, value=f"=F{row}*{aiu_ref}")
            ws.cell(row=row, column=7).number_format = CURRENCY_FMT
            ws.cell(row=row, column=8, value=f"=F{row}*{fin_ref}*{rate_ref}*{months_ref}")
            ws.cell(row=row, column=8).number_format = CURRENCY_FMT
            ws.cell(row=row, column=9, value=f"=F{row}+G{row}+H{row}")
            ws.cell(row=row, column=9).number_format = CURRENCY_FMT

            for col in range(1, 10):
                ws.cell(row=row, column=col).font = FONT_NORMAL
                ws.cell(row=row, column=col).border = BORDER_ALL
            row += 1

        section_last = row - 1

        ws.merge_cells(f"A{row}:E{row}")
        c = ws.cell(row=row, column=1,
                    value=f"SUBTOTAL {section['label'].upper()}")
        c.font = FONT_TOTAL
        c.fill = FILL_TOTAL
        c.alignment = ALIGN_RIGHT

        for col, letter in [(6,"F"),(7,"G"),(8,"H"),(9,"I")]:
            cell = ws.cell(row=row, column=col,
                           value=f"=SUM({letter}{section_first}:{letter}{section_last})")
            cell.number_format = CURRENCY_FMT
            cell.font = FONT_TOTAL
            cell.fill = FILL_TOTAL

        for col in range(1, 10):
            ws.cell(row=row, column=col).fill = FILL_TOTAL
            ws.cell(row=row, column=col).border = BORDER_ALL

        section_subtotal_rows.append(row)
        row += 2

    # Total general
    for col in range(1, 10):
        ws.cell(row=row, column=col).fill = PatternFill("solid", fgColor="1A237E")
        ws.cell(row=row, column=col).border = BORDER_ALL
        ws.cell(row=row, column=col).font = Font(name="Arial", size=12, bold=True, color="FFFFFF")

    ws.merge_cells(f"A{row}:E{row}")
    ws.cell(row=row, column=1, value="TOTAL GENERAL DEL PROYECTO").alignment = ALIGN_RIGHT

    for col, letter in [(6,"F"),(7,"G"),(8,"H"),(9,"I")]:
        refs = "+".join(f"{letter}{r}" for r in section_subtotal_rows)
        ws.cell(row=row, column=col,
                value=f"={refs}" if refs else "=0").number_format = CURRENCY_FMT

    return ws


# ---------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------

def export_to_excel(project, calculator, output_path: str, section_ids: list = None) -> str:
    """
    Genera el Excel con:
    - Hoja 1: Resumen (formato oficial Bidding Schedule)
    - Hoja 2: Bidding Schedule detallado
    - Hoja 3: Breakdown de costos

    Si `section_ids` es provisto, solo esas secciones se exportarán como hojas
    adicionales (las tres hojas canónicas siempre se generan).
    """
    wb = Workbook()
    wb.remove(wb.active)

    _build_resumen_oficial(wb, project, calculator)
    _build_bidding_schedule(wb, project, calculator)
    _build_breakdown(wb, project, calculator)

    # HOJAS POR SECCIÓN: una hoja por cada sección con sus ítems
    target_sections = project.sections
    if section_ids is not None:
        target_sections = [s for s in project.sections if s.get('id') in section_ids]

    for section in target_sections:
        items = project.get_items(section["id"])
        # Create a sheet for every section, even if it has no items. This
        # matches user expectation that selected sections always appear in
        # the exported workbook.
        _build_section_sheet(wb, section, items)

    wb.save(output_path)
    return output_path


def _sanitize_sheet_name(name: str) -> str:
    # Excel sheet name max 31 chars and cannot contain [:\\/?*[]]
    invalid = set(':/\\?*[]')
    cleaned = ''.join(c for c in name if c not in invalid)
    if len(cleaned) > 31:
        cleaned = cleaned[:31]
    return cleaned or 'Sheet'


def _build_section_sheet(wb, section, items):
    """Crea una hoja por sección con lista de ítems y subtotal.

    Si la sección corresponde a la plantilla MAT CAMPAMENT (por nombre), copia la
    hoja de plantilla `MAT_CAMPAMENT_template` desde `data/excel_templates.xlsx`
    y la puebla con los ítems.
    """
    label = (section.get('label') or '').upper()
    if label in {'DBA', 'BDA'}:
        sname = 'DBA'
    elif label == 'BASE DE DATOS':
        sname = 'Base de Datos'
    else:
        title = f"{section.get('num','')}-{section.get('label','') }"
        sname = _sanitize_sheet_name(title)
    # If a sheet with the canonical sanitized name already exists, reuse it
    # to avoid creating duplicates (fast fix for accidental double-creation).
    if sname in wb.sheetnames:
        return wb[sname]
    # ensure unique name if collision later (append suffix)
    base = sname
    i = 1
    while sname in wb.sheetnames:
        sname = f"{base}_{i}"
        if len(sname) > 31:
            sname = sname[:31]
        i += 1

    if label in {'DBA', 'BDA'}:
        return _build_dba_sheet(wb, section, items, sname)

    if (
        label == 'APUS'
        or label in {'BDA', 'BASE DE DATOS'}
        or 'APUS' in label
        or 'DBA' in label
        or 'BDA' in label
        or 'BASE DE DATOS' in label
    ):
        template_name = '4. APUS' if 'APUS' in label else '5. Base de Datos.'
        template_file = 'APUSPLANT.xlsx' if 'APUS' in label else 'BDPLANT.xlsx'
        template_path = path.join('data', template_file)
        if path.exists(template_path):
            try:
                return _build_catalog_template_sheet(
                    wb, section, items, sname, template_path, template_name
                )
            except Exception:
                logger.warning(
                    "No se pudo usar la plantilla de catalogo %s para '%s'; "
                    "se genera una hoja generica.",
                    template_path, section.get("label", ""), exc_info=True,
                )

    if 'DESIGN AFTER AWARD' in label or 'INTERIOR PACKAGE' in label:
        tpl_path = path.join('data', '0-Hato Rincon HAP 83012(CL-3-6-26).xlsx')
        if path.exists(tpl_path):
            return _build_clearing_template_sheet(wb, section, items, sname, tpl_path)

    if 'MAT' in label and 'CAMP' in label:
        return _build_mat_campament_image_sheet(wb, section, items, sname)

    if section.get('num') in {'1.0', '2.0', '3.0', '4.0', '5.0'}:
        tpl_path = path.join('data', '0-Hato Rincon HAP 83012(CL-3-6-26).xlsx')
        if path.exists(tpl_path):
            try:
                return _build_clearing_template_sheet(
                    wb, section, items, sname, tpl_path
                )
            except Exception:
                logger.warning(
                    "No se pudo usar la plantilla %s para la seccion '%s'; "
                    "se usa la hoja generica.",
                    tpl_path, section.get("label", ""), exc_info=True,
                )

    # If this section is the MAT CAMPAMENT example, copy template sheet (always prefer template)
    if 'MAT' in label and 'CAMP' in label:
        tpl_path = path.join('data', 'excel_templates.xlsx')
        if path.exists(tpl_path):
            try:
                ws = copy_sheet_from_template(tpl_path, 'MAT_CAMPAMENT_template', wb, new_title=sname)
                # populate rows under header (header row is 3 in the template)
                _populate_mat_campament_sheet(ws, items)
                return ws
            except Exception:
                logger.warning(
                    "No se pudo copiar la plantilla MAT CAMPAMENT %s; "
                    "se usa la hoja generica.",
                    tpl_path, exc_info=True,
                )

    if 'PERSONAL' in label or 'COSTOS PERSONAL' in label:
        return _build_personal_sheet(wb, section, items, sname)
    if 'EQUIPOS' in label:
        return _build_equipment_sheet(wb, section, items, sname)
    if 'TRANSPORTE' in label:
        return _build_transport_sheet(wb, section, items, sname)
    if 'ADMIN' in label or 'ADMINISTRACION' in label:
        return _build_administracion_sheet(wb, section, items, sname)
    if 'GASTOS DISEÑO' in label or 'GASTOS DISENO' in label:
        return _build_design_sheet(wb, section, items, sname)
    if 'MATERIAL OBRA CIVIL' in label:
        return _build_material_obra_civil_sheet(wb, section, items, sname)
    if 'MAQUINARIA' in label:
        return _build_maquinaria_sheet(wb, section, items, sname)

    ws = wb.create_sheet(sname)
    ws.sheet_view.showGridLines = False

    col_widths = [10, 60, 14, 16, 24, 28]
    for idx, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    # Header
    ws.merge_cells("A1:F1")
    ws.cell(row=1, column=1, value=f"SECCIÓN {section.get('num','')} - {section.get('label','')}").font = FONT_TITLE
    ws.cell(row=2, column=1, value=f"BID: {section.get('bid','')} ").font = FONT_SUBTLE

    row = 4
    headers = ["Item No.", "Descripción", "Unidad", "Cantidad", "Precio Unit.", "Monto"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=h)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_ALL
    row += 1

    first = row
    for item in items:
        ws.cell(row=row, column=1, value=section.get('num'))
        ws.cell(row=row, column=2, value=item.get('description',''))
        ws.cell(row=row, column=3, value=item.get('unit',''))
        ws.cell(row=row, column=4, value=item.get('quantity',0))
        ws.cell(row=row, column=4).number_format = NUMBER_FMT
        ws.cell(row=row, column=5, value=item.get('unit_cost',0))
        ws.cell(row=row, column=5).number_format = CURRENCY_FMT
        ws.cell(row=row, column=6, value=f"=D{row}*E{row}")
        ws.cell(row=row, column=6).number_format = CURRENCY_FMT
        for col in range(1, 7):
            ws.cell(row=row, column=col).font = FONT_NORMAL
            ws.cell(row=row, column=col).border = BORDER_ALL
        row += 1

    last = row - 1
    # Subtotal
    ws.merge_cells(f"A{row}:E{row}")
    ws.cell(row=row, column=1, value="SUBTOTAL").font = FONT_TOTAL
    ws.cell(row=row, column=6, value=f"=SUM(F{first}:F{last})").number_format = CURRENCY_FMT
    ws.cell(row=row, column=6).font = FONT_TOTAL
    for col in range(1, 7):
        ws.cell(row=row, column=col).fill = FILL_TOTAL
        ws.cell(row=row, column=col).border = BORDER_ALL

    _apply_clearing_style(ws)
    return ws


def _build_dba_sheet(wb, section, items, sheet_name):
    """Copia y puebla la plantilla DBA real del libro entregado por el cliente."""
    template_path = path.join("data", "Summit_W9127826SA005_AH_15.08.26.xlsx")
    if not path.exists(template_path):
        raise FileNotFoundError(f"No se encontró la plantilla DBA: {template_path}")

    ws = copy_sheet_from_template(
        template_path, "12. DBA ", wb, new_title=sheet_name
    )
    first_row = 15
    template_total_row = 32

    for row in range(first_row, template_total_row):
        for column in range(1, 7):
            ws.cell(row, column).value = None

    for row_number, item in enumerate(items, first_row):
        if row_number >= template_total_row:
            break
        qty = item.get("qty", item.get("quantity", 0))
        salary = item.get("month_salary", item.get("unit_cost", 0))
        duration = item.get("months_duration", 0)
        ws.cell(row_number, 1, item.get("category", ""))
        ws.cell(row_number, 2, item.get("description", ""))
        ws.cell(row_number, 3, qty)
        ws.cell(row_number, 4, salary)
        ws.cell(row_number, 5, duration)
        ws.cell(row_number, 6, f"=ROUND(C{row_number}*D{row_number}*E{row_number},0)")

    ws.cell(template_total_row, 2, "TOTAL PAYROLL")
    ws.cell(template_total_row, 3, f"=SUM(C{first_row}:C{template_total_row - 1})")
    ws.cell(template_total_row, 6, f"=SUM(F{first_row}:F{template_total_row - 1})")
    return ws



def _build_clearing_template_sheet(wb, section, items, sheet_name, template_path):
    """Populate the client's 15-column price-breakdown layout."""
    ws = copy_sheet_from_template(
        template_path, '1.0 BB Clearing & Grubbing ', wb, new_title=sheet_name
    )

    for merged in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged))
    for row in ws.iter_rows():
        for cell in row:
            if not isinstance(cell, MergedCell):
                cell.value = None

    ws.merge_cells('A1:N1')
    ws.merge_cells('A2:N2')
    ws.cell(1, 1, 'Attachment - Price Breakdown Worksheet - Materials List')
    ws.cell(2, 1, f"SECTION {section.get('num', '')} - {section.get('label', '').upper()}")
    headers = [
        'Item', 'Description', 'Unit', 'Quantity', 'Unit cost', 'CDIRECTO',
        '% AIU', '', '% CD', '', 'TASA', 'MESES', 'COSTO', 'S/TOTAL', 'VR FINAL',
    ]
    for column, value in enumerate(headers, 1):
        ws.cell(3, column, value)
    ws.cell(2, 15, 1.0).number_format = '"$"#,##0.00'

    first_row = 7
    required_last_row = first_row + len(items)
    if required_last_row > ws.max_row:
        source_row = first_row
        for row in range(ws.max_row + 1, required_last_row + 1):
            ws.row_dimensions[row].height = ws.row_dimensions[source_row].height
            for column in range(1, 16):
                source = ws.cell(source_row, column)
                target = ws.cell(row, column)
                target._style = copy(source._style)
                target.number_format = source.number_format
                target.alignment = copy(source.alignment)
                target.font = copy(source.font)
                target.fill = copy(source.fill)
                target.border = copy(source.border)

    for row in range(first_row, max(ws.max_row, required_last_row) + 1):
        for column in range(1, 16):
            ws.cell(row, column).value = None

    for row, item in enumerate(items, first_row):
        quantity = item.get('quantity', 0)
        unit_cost = item.get('unit_cost', item.get('unit_cost_pdf', 0))
        ws.cell(row, 1, item.get('clin', section.get('num', '')))
        ws.cell(row, 2, item.get('description', ''))
        ws.cell(row, 3, item.get('unit', ''))
        ws.cell(row, 4, quantity)
        ws.cell(row, 5, unit_cost)
        ws.cell(row, 6, f'=E{row}*D{row}')
        ws.cell(row, 7, 0.15)
        ws.cell(row, 8, f'=ROUNDUP(F{row}*G{row},0)')
        ws.cell(row, 9, 0.5)
        ws.cell(row, 10, f'=I{row}*F{row}')
        ws.cell(row, 11, 0.015)
        ws.cell(row, 12, 4)
        ws.cell(row, 13, f'=J{row}*K{row}*L{row}')
        ws.cell(row, 14, f'=M{row}+H{row}+F{row}')
        ws.cell(row, 15, f'=N{row}/$O$2')

    total_row = 4
    data_last_row = max(first_row, required_last_row - 1)
    ws.cell(total_row, 6, f'=SUBTOTAL(9,F{first_row}:F{data_last_row})')
    ws.cell(total_row, 8, f'=SUBTOTAL(9,H{first_row}:H{data_last_row})')
    ws.cell(total_row, 13, f'=SUBTOTAL(9,M{first_row}:M{data_last_row})')
    ws.cell(total_row, 14, f'=SUBTOTAL(9,N{first_row}:N{data_last_row})')
    ws.cell(total_row, 15, f'=SUBTOTAL(9,O{first_row}:O{data_last_row})')

    for row in range(first_row, required_last_row):
        for column in (5, 6, 8, 10, 13, 14, 15):
            ws.cell(row, column).number_format = '"$"#,##0.00'
        for column in (7, 9, 11):
            ws.cell(row, column).number_format = '0.00'
    _style_initial_clearing_sheet(ws, section)
    return ws


def _build_catalog_template_sheet(wb, section, items, sheet_name, template_path, template_name):
    """Copy the APUS or Base de Datos layout and populate project items."""
    ws = copy_sheet_from_template(template_path, template_name, wb, new_title=sheet_name)

    if template_name == '4. APUS':
        ws.column_dimensions['G'].width = 22
        ws.column_dimensions['H'].width = 22
        ws.column_dimensions['I'].width = 22
        ws.column_dimensions['J'].width = 22
        ws.column_dimensions['K'].width = 22
        ws.column_dimensions['L'].width = 16
        ws.column_dimensions['M'].width = 16
        ws.column_dimensions['N'].width = 16
        first_row = 8
        for row in range(first_row, ws.max_row + 1):
            for column in range(2, 15):
                cell = ws.cell(row, column)
                if not isinstance(cell, MergedCell):
                    cell.value = None
        for row_number, item in enumerate(items, first_row):
            ws.cell(row_number, 2, row_number - first_row + 1)
            ws.cell(row_number, 3, item.get('catalog_type', item.get('type', '')))
            ws.cell(row_number, 4, item.get('description', ''))
            ws.cell(row_number, 5, item.get('unit', ''))
            ws.cell(row_number, 6, item.get('quantity', 0))
            ws.cell(row_number, 7, item.get('unit_cost', item.get('unit_cost_pdf', 0)))
            ws.cell(row_number, 7).number_format = '"$"#,##0.00'
    else:
        ws.column_dimensions['E'].width = 22
        ws.column_dimensions['I'].width = 22
        for row in range(2, ws.max_row + 1):
            for column in range(1, ws.max_column + 1):
                cell = ws.cell(row, column)
                if not isinstance(cell, MergedCell):
                    cell.value = None
        for row_number, item in enumerate(items, 2):
            ws.cell(row_number, 2, item.get('description', ''))
            ws.cell(row_number, 3, item.get('catalog_type', ''))
            ws.cell(row_number, 4, item.get('unit', ''))
            ws.cell(row_number, 5, item.get('unit_cost', item.get('unit_cost_pdf', 0)))
            ws.cell(row_number, 5).number_format = '"$"#,##0.00'
            ws.cell(row_number, 23, item.get('quantity', 0))
            ws.cell(row_number, 23).number_format = '#,##0.00'

    return ws


def _style_initial_clearing_sheet(ws, section):
    """Apply the supplied client design to sections 1.0 through 5.0."""
    black = "000000"
    gray = PatternFill("solid", fgColor="A6A6A6")
    pale_yellow = PatternFill("solid", fgColor="FFF2CC")
    yellow = PatternFill("solid", fgColor="FFFF00")
    green = PatternFill("solid", fgColor="CCFF00")
    cyan = PatternFill("solid", fgColor="00FFFF")
    white = PatternFill("solid", fgColor="FFFFFF")
    thin = Side(style="thin", color=black)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    widths = [10, 60, 9, 11, 24, 24, 10, 24, 10, 24, 10, 10, 24, 24, 24]
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A7"

    ws.merge_cells("A1:N1")
    ws.merge_cells("A2:N2")
    ws.cell(1, 1, "Attachment - Price Breakdown Worksheet - Materials List")
    ws.cell(2, 1, f"{section.get('num', '')}  {section.get('label', '').upper()}")
    ws.cell(1, 15, 0)
    ws.cell(1, 15).number_format = '"USD "0'
    ws.cell(2, 15, 1)
    ws.cell(2, 15).number_format = '"USD "0'

    for row in range(1, ws.max_row + 1):
        ws.row_dimensions[row].height = 20
        for column in range(1, 16):
            cell = ws.cell(row, column)
            cell.font = Font(name="Arial", size=10, color=black)
            cell.border = border
            cell.alignment = ALIGN_RIGHT if column >= 4 else ALIGN_LEFT
            cell.fill = white

    for row in (1, 2):
        for column in range(1, 16):
            cell = ws.cell(row, column)
            cell.font = Font(name="Arial", size=12 if row == 1 else 11, bold=True, color=black)
            cell.alignment = ALIGN_CENTER
            cell.fill = cyan if column == 15 else white
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 26

    header_labels = [
        "Item", "Description", "Unit", "Quantity", "Unit cost", "CDIRECTO",
        "% AIU", "", "% CD", "", "TASA", "MESES", "COSTO", "S/TOTAL", "VR FINAL",
    ]
    for column, value in enumerate(header_labels, 1):
        cell = ws.cell(3, column, value)
        cell.font = Font(name="Arial", size=10, bold=True, color=black)
        cell.fill = gray
        cell.alignment = ALIGN_CENTER
        cell.border = border
    ws.row_dimensions[3].height = 30

    # Keep the monetary result bands visible like the supplied worksheet.
    for column in (6, 8):
        ws.cell(4, column).fill = yellow
    for column in (7, 9, 10, 11, 12, 13, 14):
        ws.cell(4, column).fill = pale_yellow
    ws.cell(4, 15).fill = cyan
    for column in range(1, 16):
        ws.cell(4, column).font = Font(name="Arial", size=10, bold=True, color=black)

    for row in range(5, ws.max_row + 1):
        for column in range(1, 16):
            ws.cell(row, column).fill = white
        ws.cell(row, 15).fill = cyan
        if row == ws.max_row:
            for column in range(1, 16):
                ws.cell(row, column).fill = yellow
                ws.cell(row, column).font = Font(name="Arial", size=10, bold=True, color=black)


def _build_personal_sheet(wb, section, items, sheet_name):
    """Create the PERSONAL payroll sheet using the client's visual layout."""
    ws = wb.create_sheet(sheet_name)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A4"

    widths = [28, 10, 12, 12, 12, 31, 12, 12, 12, 13, 13]
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width

    black = "000000"
    gray = PatternFill("solid", fgColor="B7B7B7")
    yellow = PatternFill("solid", fgColor="FFFF00")
    cyan = PatternFill("solid", fgColor="CCFFFF")
    white = PatternFill("solid", fgColor="FFFFFF")
    thin = Side(style="thin", color=black)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.merge_cells("A1:K1")
    title = ws.cell(row=1, column=1,
                    value=f"COSTOS PERSONAL {section.get('label', '').upper()}")
    title.font = Font(name="Arial", size=14, bold=True, color=black)
    title.fill = gray
    title.alignment = ALIGN_CENTER
    ws.row_dimensions[1].height = 28

    headers = [
        "CARGO", "CANTIDAD", "SALARIO\nBASE", "HORAS\nEXTRA",
        "VALOR\nVIATICOS", "Sub Total (Salario Base +\nPrestaciones + Prima de\nLocalización)",
        "Meses en\nla Obra", "Valor\nParcial", "FACTOR EN\nOBRA", "DIAS HOMBRE\nOBRA",
    ]
    for column, heading in enumerate(headers, 1):
        cell = ws.cell(row=3, column=column, value=heading)
        cell.font = Font(name="Arial", size=10, bold=True, color=black)
        cell.fill = gray
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
    ws.row_dimensions[3].height = 58

    first_row = 4
    for row, item in enumerate(items, first_row):
        values = [
            item.get("cargo", item.get("description", "")),
            item.get("quantity", 0),
            item.get("salario_base", 0),
            item.get("horas_extra", 0),
            item.get("viaticos", 0),
            item.get("subtotal", 0),
            item.get("meses_obra", 0),
            item.get("valor_parcial", 0),
            item.get("factor_obra", item.get("factor", 1)),
            item.get("dias_hombre", 0),
        ]
        for column, value in enumerate(values, 1):
            cell = ws.cell(row=row, column=column, value=value)
            cell.font = Font(name="Arial", size=10, color=black)
            cell.border = border
            cell.fill = yellow if column == 3 else white
            cell.alignment = ALIGN_LEFT if column == 1 else ALIGN_RIGHT
            if column in (3, 5, 6, 8):
                cell.number_format = '"$"#,##0.00'
            elif column in (2, 7, 9, 10):
                cell.number_format = '#,##0.00'
        ws.row_dimensions[row].height = 20

    total_row = first_row + len(items)
    for column in range(1, 11):
        cell = ws.cell(row=total_row, column=column)
        cell.border = border
        cell.font = Font(name="Arial", size=10, bold=True, color=black)
    ws.cell(row=total_row, column=1, value="TOTAL PERSONAL NOMINA")
    ws.cell(row=total_row, column=2, value=f"=SUM(B{first_row}:B{total_row - 1})")
    ws.cell(row=total_row, column=10, value=f"=SUM(J{first_row}:J{total_row - 1})")
    ws.cell(row=total_row, column=2).number_format = '#,##0.00'
    ws.cell(row=total_row, column=10).number_format = '#,##0.00'

    info_row = total_row + 1
    for label_text, row_offset in (("DÓLAR", 0), ("MESES OBRA", 1), ("MESES OFICINA", 2), ("PESO A TRANSPORTAR", 3)):
        row = info_row + row_offset
        ws.cell(row=row, column=1, value=label_text)
        ws.cell(row=row, column=1).fill = gray
        ws.cell(row=row, column=1).font = Font(name="Arial", size=10, bold=True, color=black)
        ws.cell(row=row, column=1).border = border
        ws.cell(row=row, column=2).border = border
        ws.cell(row=row, column=2).fill = yellow if row_offset == 3 else white

    ws.cell(row=info_row, column=2, value=1.0).number_format = '"$"#,##0.00'
    ws.cell(row=info_row + 3, column=2, value=0).number_format = '#,##0.00'

    total_col_row = total_row + 1
    ws.merge_cells(start_row=total_col_row, start_column=6, end_row=total_col_row, end_column=8)
    ws.cell(row=total_col_row, column=6, value="TOTAL COL")
    ws.cell(row=total_col_row, column=9, value=0).number_format = '"$"#,##0.00'
    ws.merge_cells(start_row=total_col_row + 1, start_column=6, end_row=total_col_row + 1, end_column=8)
    ws.cell(row=total_col_row + 1, column=6, value="TOTAL US")
    ws.cell(row=total_col_row + 1, column=9, value=0).number_format = '"$"#,##0.00'
    for row in (total_col_row, total_col_row + 1):
        for column in range(6, 10):
            cell = ws.cell(row=row, column=column)
            cell.border = border
            cell.font = Font(name="Arial", size=10, bold=True, color=black)
            cell.fill = cyan
            cell.alignment = ALIGN_CENTER if column < 9 else ALIGN_RIGHT

    return ws


def _build_equipment_sheet(wb, section, items, sheet_name):
    """Create the EQUIPOS worksheet using the supplied gray/green layout."""
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [34, 16, 14, 12, 15, 16, 12, 15, 14])
    colors = _template_colors()

    _merged_title(ws, "A1:I1", f"COSTOS DE EQUIPOS- {section.get('label', '').upper()}", colors)
    headers = [
        "DESCRIPTION", "MONTHLY/DAILY\nRATE", "TIME\n(MONTH)", "QTY", "COST (U$)",
        "EQUIPMENT\nWEIGHT(t)", "FUEL (GL)", "FUEL COST\n(U$)", "FUEL\nWEIGHT(t)",
    ]
    _write_template_headers(ws, 3, headers, colors)

    for row, item in enumerate(items, 4):
        values = [
            item.get("description", ""), item.get("unit_cost", 0),
            item.get("quantity", 0), item.get("cantidad", item.get("quantity", 0)),
            item.get("subtotal", 0), item.get("peso", ""),
            item.get("combustible", ""), item.get("costo_combustible", 0),
            item.get("peso_combustible", ""),
        ]
        _write_template_row(ws, row, values, colors, green_columns=(2,))

    total_row = max(4, 4 + len(items))
    _write_total_row(ws, total_row, "TOTAL", 8, colors)
    _write_label_value(ws, total_row + 1, 2, "VALOR DÓLAR", 4, 1.0, colors, green=True)
    _write_label_value(ws, total_row + 2, 6, "PESO TOTAL", 7, 0, colors)
    _write_label_value(ws, total_row + 3, 6, "TOTAL", 8, 0, colors, cyan=True)
    return ws


def _build_transport_sheet(wb, section, items, sheet_name):
    """Create the TRANSPORTE worksheet using the supplied five-column layout."""
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [38, 20, 14, 18, 18])
    colors = _template_colors()

    _merged_title(ws, "A1:E1", f"COSTOS DE TRANSPORTE- {section.get('label', '').upper()}", colors)
    _write_template_headers(ws, 3,
                            ["", "TOTAL WEIGHT (t)", "%", "PESO REAL", "COSTO TERRESTRE"],
                            colors)

    for row, item in enumerate(items, 4):
        values = [
            item.get("description", ""), item.get("peso_total", 0),
            item.get("porcentaje", 0), item.get("peso_real", 0),
            item.get("costo_terrestre", 0),
        ]
        _write_template_row(ws, row, values, colors, green_columns=(5,))

    total_row = max(4, 4 + len(items))
    _write_total_row(ws, total_row, "TOTAL PESO MATERIALES", 5, colors, yellow=True)
    for offset, text in enumerate(("EQUIPMENT", "EQUIPMENT FUEL", "CAMPAMENTO Y VARIOS", "PESO PERSONAL A TRANSPORTAR", "OTROS"), 1):
        _write_label_value(ws, total_row + offset, 1, text, 2, 0, colors)
    _write_label_value(ws, total_row + 6, 1, "TOTAL PESO OPERACIÓN", 2, 0, colors, yellow=True)
    _write_label_value(ws, total_row + 7, 1, "TOTAL PESO A TRANSPORTAR", 2, 0, colors, yellow=True)
    _write_label_value(ws, total_row + 8, 1, "COSTO TOTAL TRANSPORTE TON/KM", 2, 0, colors)
    _write_label_value(ws, total_row + 9, 1, "COSTO TRANSPORTE", 2, 0, colors, green=True)
    _write_label_value(ws, total_row + 11, 2, "COSTO TONELADA", 2, 0, colors, green=True)
    _write_label_value(ws, total_row + 12, 2, "VALOR DÓLAR", 2, 1.0, colors, green=True)
    return ws


def _build_design_sheet(wb, section, items, sheet_name):
    """Create the GASTOS DE DISEÑO worksheet using the supplied layout."""
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [42, 18, 18, 12, 16, 16])
    colors = _template_colors()

    _write_label_value(ws, 1, 3, "Dólar", 4, 1.0, colors, green=True)
    _merged_title(ws, "A2:C2", "COSTOS DE DISEÑO", colors)
    _write_template_headers(ws, 3, ["ACTIVIDAD", "COSTO DISEÑOS", "COSTO PPTO"], colors)

    for row, item in enumerate(items, 4):
        values = [
            item.get("description", item.get("actividad", "")),
            item.get("costdis", 0), item.get("costppto", 0),
        ]
        _write_template_row(ws, row, values, colors, green_columns=(2,))

    total_row = max(4, 4 + len(items))
    _write_total_row(ws, total_row, "", 3, colors, yellow=True)
    ws.cell(row=total_row, column=2).value = 0
    ws.cell(row=total_row, column=3).value = 0
    ws.cell(row=total_row, column=2).number_format = '"$"#,##0.00'
    ws.cell(row=total_row, column=3).number_format = '"USD"#,##0.00'
    return ws


def _red_template_header(ws, row, headers, colors):
    red = PatternFill("solid", fgColor="FF0000")
    white_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    for column, value in enumerate(headers, 1):
        cell = ws.cell(row=row, column=column, value=value)
        cell.fill = red
        cell.font = white_font
        cell.border = colors["border"]
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 42


def _build_material_obra_civil_sheet(wb, section, items, sheet_name):
    """Create the red-header civil materials and roof-cover worksheet."""
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [34, 13, 13, 13, 38, 14, 18, 22, 24, 26, 14])
    colors = _template_colors()
    ws.merge_cells("A1:K3")
    ws["A1"] = "PROYECTO CENTRO EDUCATIVO\nCOMUNIDAD HATO RINCON / COMARCA NGOBE BUGLE\nPRELIMINAR DE COSTOS OBRA CIVIL Y CUBIERTA DE TECHO."
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="FF0000")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    for row in range(1, 4):
        ws.row_dimensions[row].height = 22

    civil_header = [
        "MATERIALES OBRA CIVIL", "FASE 1", "FASE 2", "FASE 3",
        "OBSERVACIONES DEL MATERIAL", "TOTAL", "PRECIO UNITARIO",
        "COSTO DE MATERIAL", "COSTO DE TRANSPORTE", "COSTO TOTAL CON TRANSPORTE", "",
    ]
    _red_template_header(ws, 5, civil_header, colors)
    ws.cell(6, 2, "Opción 1")
    ws.cell(6, 3, "Opción 2")
    ws.cell(6, 4, "Opción 3-4")
    for column in range(1, 11):
        cell = ws.cell(6, column)
        cell.font = Font(name="Arial", size=10, bold=True, italic=True)
        cell.alignment = ALIGN_CENTER
        cell.border = colors["border"]
    for column in range(1, 11):
        ws.cell(7, column).border = colors["border"]

    civil_items = [item for item in items if item.get("material_block", "civil") != "roof"]
    roof_items = [item for item in items if item.get("material_block") == "roof"]
    first_row = 8
    for row_number, item in enumerate(civil_items, first_row):
        values = [
            item.get("description", ""), item.get("fase1", 0), item.get("fase2", 0),
            item.get("fase3", 0), item.get("observaciones", ""),
            item.get("total", item.get("quantity", 0)), item.get("precio_unit", item.get("unit_cost", 0)),
            item.get("costo_mat", 0), item.get("costo_transp", 0), item.get("costo_total", 0),
        ]
        _write_template_row(ws, row_number, values, colors, green_columns=(7,))
        for column in range(1, 11):
            ws.cell(row_number, column).border = colors["border"]
    civil_total = max(first_row + len(civil_items), 15)
    ws.cell(civil_total, 1, "TOTAL")
    ws.cell(civil_total, 6, f"=SUM(F{first_row}:F{civil_total - 1})")
    ws.cell(civil_total, 8, f"=SUM(H{first_row}:H{civil_total - 1})")
    ws.cell(civil_total, 9, f"=SUM(I{first_row}:I{civil_total - 1})")
    ws.cell(civil_total, 10, f"=SUM(J{first_row}:J{civil_total - 1})")
    _format_total_band(ws, civil_total, 10, colors["yellow"], colors["border"])

    roof_header_row = civil_total + 3
    _red_template_header(ws, roof_header_row, [
        "CUBIERTA DE TECHO", "FASE 1", "FASE 2", "FASE 3",
        "OBSERVACIONES DEL MATERIAL", "TOTAL", "PRECIO UNITARIO",
        "COSTO DE MATERIAL", "COSTO DE TRANSPORTE", "COSTO TOTAL CON TRANSPORTE", "",
    ], colors)
    for row_number, item in enumerate(roof_items, roof_header_row + 2):
        values = [
            item.get("description", ""), item.get("fase1", 0), item.get("fase2", 0),
            item.get("fase3", 0), item.get("observaciones", ""),
            item.get("total", item.get("quantity", 0)), item.get("precio_unit", item.get("unit_cost", 0)),
            item.get("costo_mat", 0), item.get("costo_transp", 0), item.get("costo_total", 0),
        ]
        _write_template_row(ws, row_number, values, colors, green_columns=(7,))
    roof_total = max(roof_header_row + 2 + len(roof_items), roof_header_row + 6)
    ws.cell(roof_total, 1, "TOTAL")
    for column, letter in ((6, "F"), (8, "H"), (9, "I"), (10, "J")):
        ws.cell(roof_total, column, f"=SUM({letter}{roof_header_row + 2}:{letter}{roof_total - 1})")
    _format_total_band(ws, roof_total, 10, colors["yellow"], colors["border"])
    _write_label_value(ws, roof_total + 3, 8, "ESTIMADO DE COSTO DE MATERIALES OBRA CIVIL Y CUBIERTA DE TECHO", 10, 0, colors, green=True)
    _write_label_value(ws, roof_total + 6, 8, "INCREMENTO PROYECTADO 20%", 10, 0, colors, yellow=True)
    return ws


def _build_mat_campament_image_sheet(wb, section, items, sheet_name):
    """Create the MAT CAMPAMENT layout shown in the supplied reference image."""
    ws = wb.create_sheet(sheet_name)
    colors = _template_colors()
    black = colors["black"]
    gray = PatternFill("solid", fgColor="A6A6A6")
    yellow = PatternFill("solid", fgColor="FFFF00")
    green = PatternFill("solid", fgColor="CCFFCC")
    cyan = PatternFill("solid", fgColor="CCFFFF")
    border = colors["border"]

    _configure_sheet(ws, [12, 42, 14, 18, 18, 12, 18, 6])
    ws.sheet_view.showGridLines = True
    ws.freeze_panes = "A5"
    ws["F1"] = "DOLAR"
    ws["F1"].font = Font(name="Arial", size=11, bold=True, color=black)
    ws["F1"].alignment = ALIGN_CENTER
    ws["F1"].border = border
    ws["G1"] = 1.0
    ws["G1"].fill = PatternFill("solid", fgColor="00FF00")
    ws["G1"].font = Font(name="Arial", size=11, bold=True, color=black)
    ws["G1"].number_format = '"$"#,##0.00'
    ws["G1"].alignment = ALIGN_RIGHT
    ws["G1"].border = border

    ws.merge_cells("A3:G3")
    ws["A3"] = "COSTOS DE MAT CAMPAMENTO"
    ws["A3"].font = Font(name="Arial", size=14, bold=True, color=black)
    ws["A3"].fill = gray
    ws["A3"].alignment = ALIGN_CENTER
    for cell in ws["A3:G3"][0]:
        cell.fill = gray
        cell.border = border
    headers = ["CLIN", "DESCRIPTION", "CANT", "PESO A TRANSP", "UNIT PRICE", "FACTOR", "AMOUNT"]
    _write_template_headers(ws, 4, headers, colors)
    for column in range(1, 8):
        ws.cell(4, column).fill = gray

    first_row = 5
    for row_number, item in enumerate(items, first_row):
        values = [
            item.get("clin", ""), item.get("description", ""),
            item.get("quantity", 0), item.get("peso", 0),
            item.get("unit_cost", item.get("unit_cost_pdf", 0)),
            item.get("factor", 1), item.get("amount", 0),
        ]
        _write_template_row(ws, row_number, values, colors, green_columns=(5,))
        ws.cell(row_number, 5).fill = yellow
        ws.cell(row_number, 7, f"=C{row_number}*E{row_number}*F{row_number}")
        for column in (5, 7):
            ws.cell(row_number, column).number_format = '"$"#,##0.00'

    subtotal_row = max(first_row + len(items), 12)
    for column in range(1, 8):
        ws.cell(subtotal_row, column).border = border
    ws.cell(subtotal_row, 3, "PESO A TRASP")
    ws.cell(subtotal_row, 3).font = Font(name="Arial", size=10, bold=True)
    ws.cell(subtotal_row, 4, 0.86)
    ws.cell(subtotal_row, 4).fill = yellow
    ws.cell(subtotal_row, 4).number_format = '0.00'
    ws.cell(subtotal_row, 5, "Ton")
    ws.cell(subtotal_row, 6, "TOTAL")
    ws.cell(subtotal_row, 7, f"=SUM(G{first_row}:G{subtotal_row - 1})")
    ws.cell(subtotal_row, 7).fill = green
    ws.cell(subtotal_row, 7).number_format = '"$"#,##0.00'

    general_row = subtotal_row + 1
    ws.cell(general_row, 1, "0005 AA")
    ws.cell(general_row, 2, "GENERAL & ADMINISTRATIVE OVERHEADS")
    ws.cell(general_row, 6, "TOTAL")
    ws.cell(general_row, 7, "US$0,00")
    ws.cell(general_row, 6).fill = green
    ws.cell(general_row, 7).fill = green
    for column in range(1, 8):
        ws.cell(general_row, column).border = border
    total_row = general_row + 3
    ws.cell(total_row, 6, "TOTAL")
    ws.cell(total_row, 7, f"=G{subtotal_row}")
    ws.cell(total_row, 6).fill = cyan
    ws.cell(total_row, 7).fill = cyan
    ws.cell(total_row, 7).number_format = '"US$"#,##0.00'
    for column in range(6, 8):
        ws.cell(total_row, column).border = border
        ws.cell(total_row, column).font = Font(name="Arial", size=11, bold=True)
    return ws


def _build_maquinaria_sheet(wb, section, items, sheet_name):
    """Create the red-header machinery rental worksheet."""
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [42, 16, 22, 24, 18, 18, 16, 12])
    colors = _template_colors()
    ws.merge_cells("A1:H2")
    ws["A1"] = "Cálculo estimado de costo de alquiler de maquinaria para remoción y movimiento de tierra y adecuación de entrada."
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="FF0000")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    _red_template_header(ws, 3, ["Equipo", "cant", "Total de horas estimadas", "Costo total de horas", "Transporte", "Total", "", ""], colors)
    first_row = 4
    for row_number, item in enumerate(items, first_row):
        values = [
            item.get("equipo", item.get("description", "")), item.get("cant", item.get("quantity", 0)),
            item.get("horas", 0), item.get("costo_horas", item.get("unit_cost", 0)),
            item.get("transporte", 0), item.get("total", item.get("subtotal", 0)),
        ]
        _write_template_row(ws, row_number, values, colors)
    total_row = max(first_row + len(items), 9)
    ws.cell(total_row, 1, "TOTAL")
    for column, letter in ((2, "B"), (3, "C"), (4, "D"), (5, "E"), (6, "F")):
        ws.cell(total_row, column, f"=SUM({letter}{first_row}:{letter}{total_row - 1})")
    _format_total_band(ws, total_row, 6, colors["yellow"], colors["border"])
    _write_label_value(ws, total_row + 1, 1, "Estos costos son tomados de diferentes cotizaciones realizadas a empresas locales y de la provincia que tienen la disponibilidad de colocar la maquinaria en el sitio", 2, "", colors, green=True)
    _write_label_value(ws, total_row + 1, 6, "M3", 8, 0, colors)
    _write_label_value(ws, total_row + 2, 6, "VRM3", 8, 0, colors)
    _write_label_value(ws, total_row + 4, 6, "Costo estimado de maquinaria con proyección del 20%", 6, 0, colors, green=True)
    return ws


def _build_administracion_sheet(wb, section, items, sheet_name):
    """Create the ADMINISTRACION worksheet (style-only builder).

    Uses a six-column layout matching the visual style from the provided
    sample: Descripción, Cantidades, Valores, Total, Factor, Vr a Cargar.
    """
    ws = wb.create_sheet(sheet_name)
    _configure_sheet(ws, [48, 12, 14, 14, 10, 14])
    colors = _template_colors()

    _merged_title(ws, "A1:F1", f"ADMINISTRACIÓN - {section.get('label','').upper()}", colors)
    # Header row
    headers = [
        "DESCRIPCIÓN", "CANTIDADES", "VALORES", "TOTAL", "FACTOR", "VR A CARGAR",
    ]
    _write_template_headers(ws, 3, headers, colors)

    # Populate rows
    first_row = 4
    for row, item in enumerate(items, first_row):
        desc = item.get('description', '')
        qty = item.get('quantity', 0)
        val = item.get('unit_cost', item.get('value', 0))
        factor = item.get('factor', 1)

        total_expr = qty * val if isinstance(qty, (int, float)) and isinstance(val, (int, float)) else 0

        values = [desc, qty, val, total_expr, factor, total_expr * factor]
        # Use green columns for monetary values (3 and 6)
        _write_template_row(ws, row, values, colors, green_columns=(3, 6))

    total_row = max(first_row, first_row + len(items))
    _write_total_row(ws, total_row, "SUBTOTAL", 4, colors, yellow=True)
    # place formula sums where appropriate
    if items:
        ws.cell(row=total_row, column=2).value = f"=SUM(B{first_row}:B{total_row - 1})"
        ws.cell(row=total_row, column=3).value = f"=SUM(C{first_row}:C{total_row - 1})"
        ws.cell(row=total_row, column=4).value = f"=SUM(D{first_row}:D{total_row - 1})"
        ws.cell(row=total_row, column=6).value = f"=SUM(F{first_row}:F{total_row - 1})"

    # Format numeric columns
    for r in range(first_row, total_row + 1):
        if r >= first_row:
            for c in (2, 3, 4, 5, 6):
                cell = ws.cell(row=r, column=c)
                if isinstance(cell.value, (int, float)) or (isinstance(cell.value, str) and cell.value.startswith('=') ):
                    cell.number_format = '"$"#,##0.00'

    return ws


def _template_colors():
    return {
        "black": "000000",
        "gray": PatternFill("solid", fgColor="A6A6A6"),
        "green": PatternFill("solid", fgColor="A9D18E"),
        "yellow": PatternFill("solid", fgColor="FFFF00"),
        "cyan": PatternFill("solid", fgColor="CCFFFF"),
        "white": PatternFill("solid", fgColor="FFFFFF"),
        "border": Border(left=Side(style="thin", color="000000"),
                          right=Side(style="thin", color="000000"),
                          top=Side(style="thin", color="000000"),
                          bottom=Side(style="thin", color="000000")),
    }


def _configure_sheet(ws, widths):
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A4"
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width


def _merged_title(ws, cell_range, value, colors):
    ws.merge_cells(cell_range)
    cell = ws[cell_range.split(":")[0]]
    cell.value = value
    cell.font = Font(name="Arial", size=14, bold=True, color=colors["black"])
    cell.fill = colors["gray"]
    cell.alignment = ALIGN_CENTER
    for row in ws[cell_range]:
        for cell in row:
            cell.fill = colors["gray"]
            cell.border = colors["border"]
    ws.row_dimensions[cell.row].height = 28


def _write_template_headers(ws, row, headers, colors):
    for column, value in enumerate(headers, 1):
        cell = ws.cell(row=row, column=column, value=value)
        cell.font = Font(name="Arial", size=10, bold=True, color=colors["black"])
        cell.fill = colors["gray"]
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = colors["border"]
    ws.row_dimensions[row].height = 46


def _write_template_row(ws, row, values, colors, green_columns=()):
    for column, value in enumerate(values, 1):
        cell = ws.cell(row=row, column=column, value=value)
        cell.font = Font(name="Arial", size=10, color=colors["black"])
        cell.fill = colors["green"] if column in green_columns else colors["white"]
        cell.border = colors["border"]
        cell.alignment = ALIGN_LEFT if column == 1 else ALIGN_RIGHT
        if column > 1 and isinstance(value, (int, float)):
            cell.number_format = '"$"#,##0.00' if column in (2, 5, 8) else '#,##0.00'
    ws.row_dimensions[row].height = 20


def _write_total_row(ws, row, label, value_column, colors, yellow=False):
    for column in range(1, ws.max_column + 1):
        cell = ws.cell(row=row, column=column)
        cell.border = colors["border"]
        cell.fill = colors["yellow"] if yellow else colors["gray"]
        cell.font = Font(name="Arial", size=10, bold=True, color=colors["black"])
    ws.cell(row=row, column=1, value=label)
    ws.cell(row=row, column=value_column, value=0).number_format = '"$"#,##0.00'


def _format_total_band(ws, row, last_column, fill, border):
    for column in range(1, last_column + 1):
        cell = ws.cell(row=row, column=column)
        cell.fill = fill
        cell.border = border
        cell.font = Font(name="Arial", size=10, bold=True, color="000000")
        if column >= 6:
            cell.number_format = '"$"#,##0.00'


def _write_label_value(ws, row, label_column, label, value_column, value, colors, green=False, cyan=False, yellow=False):
    label_cell = ws.cell(row=row, column=label_column, value=label)
    value_cell = ws.cell(row=row, column=value_column, value=value)
    for cell in (label_cell, value_cell):
        cell.border = colors["border"]
        cell.font = Font(name="Arial", size=10, bold=True, color=colors["black"])
        cell.alignment = ALIGN_RIGHT if cell is value_cell else ALIGN_LEFT
    if green:
        value_cell.fill = colors["green"]
    elif cyan:
        value_cell.fill = colors["cyan"]
    elif yellow:
        label_cell.fill = colors["yellow"]
        value_cell.fill = colors["yellow"]
    value_cell.number_format = '"$"#,##0.00' if isinstance(value, (int, float)) else 'General'


def _apply_clearing_style(ws):
    """Apply the shared Clearing visual style without changing worksheet data."""
    black = "000000"
    gray = PatternFill("solid", fgColor="A6A6A6")
    header_gray = PatternFill("solid", fgColor="D9D9D9")
    subtotal_yellow = PatternFill("solid", fgColor="FFFF00")
    white = PatternFill("solid", fgColor="FFFFFF")
    thin_black = Side(style="thin", color=black)
    medium_black = Side(style="medium", color=black)
    thin_border = Border(left=thin_black, right=thin_black,
                         top=thin_black, bottom=thin_black)

    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A5"
    widths = [10, 60, 12, 12, 16, 18]
    for column, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(column)].width = width

    for row in range(1, ws.max_row + 1):
        ws.row_dimensions[row].height = 20
        for column in range(1, 7):
            cell = ws.cell(row=row, column=column)
            cell.font = Font(name="Arial", size=10, color=black)
            cell.border = thin_border
            cell.alignment = ALIGN_RIGHT if column >= 4 else ALIGN_LEFT

    for column in range(1, 7):
        title_cell = ws.cell(row=1, column=column)
        title_cell.fill = gray
        title_cell.font = Font(name="Arial", size=14, bold=True, color=black)
        title_cell.alignment = ALIGN_CENTER
        title_cell.border = Border(top=medium_black, bottom=medium_black,
                                   left=thin_black, right=thin_black)

        header_cell = ws.cell(row=4, column=column)
        header_cell.fill = header_gray
        header_cell.font = Font(name="Arial", size=10, bold=True, color=black)
        header_cell.alignment = ALIGN_CENTER

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[4].height = 30
    ws.cell(row=2, column=1).font = Font(name="Arial", size=10, bold=True, color=black)

    subtotal_row = ws.max_row
    for column in range(1, 7):
        cell = ws.cell(row=subtotal_row, column=column)
        cell.fill = subtotal_yellow
        cell.font = Font(name="Arial", size=10, bold=True, color=black)
        cell.border = thin_border
        cell.alignment = ALIGN_RIGHT if column == 6 else ALIGN_LEFT

    for row in range(5, subtotal_row):
        for column in range(1, 7):
            ws.cell(row=row, column=column).fill = white


def _populate_mat_campament_sheet(ws, items):
    """Write items into MAT_CAMPAMENT_template table area.

    Assumes headers are on row 3 and data starts at row 4 and columns:
    1=CLIN,2=DESCRIPTION,3=CANT,4=PESO,5=UNIT PRICE,6=FACTOR,7=AMOUNT
    """
    header_row = 3
    start_row = header_row + 1

    # Keep the template rows and their styles; only replace sample values.
    max_r = ws.max_row
    subtotal_row = None
    for r in range(start_row, max_r + 1):
        v = ws.cell(row=r, column=1).value
        if v and isinstance(v, str) and 'PESO' in v.upper():
            subtotal_row = r
            break

    if subtotal_row is None:
        subtotal_row = ws.max_row + 1

    available_rows = subtotal_row - start_row
    extra_rows = max(0, len(items) - available_rows)
    if extra_rows:
        ws.insert_rows(subtotal_row, amount=extra_rows)
        source_row = start_row
        for new_row in range(subtotal_row, subtotal_row + extra_rows):
            ws.row_dimensions[new_row].height = ws.row_dimensions[source_row].height
            for col in range(1, 8):
                source = ws.cell(row=source_row, column=col)
                target = ws.cell(row=new_row, column=col)
                if source.has_style:
                    target._style = copy(source._style)
                if source.number_format:
                    target.number_format = source.number_format
                target.alignment = copy(source.alignment)
                target.font = copy(source.font)
                target.fill = copy(source.fill)
                target.border = copy(source.border)

    row = start_row
    money_fmt = '"$"#,##0.00'

    for clear_row in range(start_row, subtotal_row + extra_rows):
        for col in range(1, 8):
            ws.cell(row=clear_row, column=col).value = None

    for item in items:
        clin = item.get('clin', '')
        desc = item.get('description', '')
        cant = item.get('quantity', 0)
        peso = item.get('peso', '')
        unit_price = item.get('unit_cost', 0)
        factor = item.get('factor', 1)

        ws.cell(row=row, column=1, value=clin)
        ws.cell(row=row, column=2, value=desc)
        ws.cell(row=row, column=3, value=cant)
        ws.cell(row=row, column=4, value=peso)

        up = ws.cell(row=row, column=5, value=unit_price)
        up.number_format = money_fmt
        # highlight unit price cell if template used yellow fill already

        ws.cell(row=row, column=6, value=factor)

        amt = ws.cell(row=row, column=7, value=cant * unit_price * factor)
        amt.number_format = money_fmt

        row += 1
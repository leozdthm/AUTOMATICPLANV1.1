"""
Generate an Excel template workbook with a MAT_CAMPAMENT table.
Run: python tools/generate_mat_campament_template.py
Creates: data/excel_templates.xlsx with sheet 'MAT_CAMPAMENT_template'
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, NamedStyle
from openpyxl.utils import get_column_letter

os.makedirs(os.path.join(os.getcwd(), "data"), exist_ok=True)

def make_mat_campament_template(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "MAT_CAMPAMENT_template"

    # column widths similar to screenshot
    widths = [9, 48, 10, 14, 14, 10, 14]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Title (merged)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=7)
    title_cell = ws.cell(row=1, column=1, value="COSTOS DE MAT CAMPAMENTO")
    title_cell.font = Font(size=14, bold=True)
    title_cell.fill = PatternFill(fill_type="solid", start_color="BDBDBD", end_color="BDBDBD")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")

    # Header row (row 3 to leave a blank row)
    headers = ["CLIN", "DESCRIPTION", "CANT", "PESO A TRANSP", "UNIT PRICE", "FACTOR", "AMOUNT"]
    header_fill = PatternFill(fill_type="solid", start_color="D1D5DB", end_color="D1D5DB")
    bold = Font(bold=True)
    thin = Side(border_style="thin", color="000000")
    header_border = Border(left=thin, right=thin, top=thin, bottom=thin)

    header_row = 3
    for col, h in enumerate(headers, start=1):
        c = ws.cell(row=header_row, column=col, value=h)
        c.font = bold
        c.fill = header_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = header_border

    # Sample item rows (based on your screenshot)
    items = [
        ("", "GASTOS ASEO CAMPAMENTO", 36, 50, 55, 1),
        ("", "CARTELERAS DE OBRA", 2, 50, 50, 1),
        ("", "CAMILLAS -BOTIQUINES-EXTINTORES", 1, 200, 45, 1),
        ("", "SENALIZACION", 12, 20, 95, 1),
        ("", "CINTA PARA TUBERÍAS", 1, 40, 1125, 1),
        ("", "DOTACIONES CASAS /campamentos", 2, 500, 1250, 1),
        ("", "campamento/ricardo morales", 1, 1, 6500, 2),
    ]

    row = header_row + 1
    yellow_fill = PatternFill(fill_type="solid", start_color="FFF59D", end_color="FFF59D")
    money_fmt = '"$"#,##0.00'
    for it in items:
        clin, desc, cant, peso, unit_price, factor = it
        ws.cell(row=row, column=1, value=clin)
        ws.cell(row=row, column=2, value=desc)
        ws.cell(row=row, column=3, value=cant)
        ws.cell(row=row, column=4, value=peso)
        up_cell = ws.cell(row=row, column=5, value=unit_price/1 if isinstance(unit_price, (int,float)) else unit_price)
        up_cell.fill = yellow_fill
        up_cell.number_format = money_fmt
        ws.cell(row=row, column=6, value=factor)
        amt_cell = ws.cell(row=row, column=7, value=(cant * unit_price * factor) if isinstance(unit_price, (int,float)) else None)
        amt_cell.number_format = money_fmt
        # borders
        for col in range(1, 8):
            ws.cell(row=row, column=col).border = header_border
            ws.cell(row=row, column=col).alignment = Alignment(vertical="center")
        row += 1

    # Subtotal rows similar to screenshot
    # Peso a trasp row
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="PESO A TRASP")
    ws.cell(row=row, column=5, value=0.86)
    ws.cell(row=row, column=5).fill = yellow_fill
    ws.cell(row=row, column=5).alignment = Alignment(horizontal="center")
    ws.cell(row=row, column=6, value="Ton")
    total_cell = ws.cell(row=row, column=7, value=19890)
    total_cell.number_format = money_fmt
    total_cell.fill = PatternFill(fill_type="solid", start_color="C6F6D5", end_color="C6F6D5")

    # Small totals block lower-right
    row += 2
    ws.cell(row=row, column=6, value="TOTAL")
    overall = ws.cell(row=row, column=7, value=19890)
    overall.number_format = money_fmt
    overall.fill = PatternFill(fill_type="solid", start_color="BEE3F8", end_color="BEE3F8")

    wb.save(path)
    print(f"Template saved to {path}")

if __name__ == '__main__':
    out = os.path.join(os.getcwd(), 'data', 'excel_templates.xlsx')
    make_mat_campament_template(out)

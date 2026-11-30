"""
core/excel_template_manager.py
Utilities to copy a template sheet from an external workbook into a destination openpyxl Workbook.
Currently uses openpyxl to copy cells, styles, merges and column widths. Designed for Windows Excel COM
copy fallback in future (xlwings) but not required for basic style fidelity.
"""
from copy import copy

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter


def _copy_column_widths(src_ws, dst_ws):
    for col, dim in src_ws.column_dimensions.items():
        try:
            dst_ws.column_dimensions[col].width = dim.width
        except Exception:
            pass


def _copy_row_heights(src_ws, dst_ws):
    for idx, dim in src_ws.row_dimensions.items():
        try:
            dst_ws.row_dimensions[idx].height = dim.height
        except Exception:
            pass


def _sanitize_sheet_name(name: str) -> str:
    invalid = set(':/\\?*[]')
    cleaned = ''.join(c for c in name if c not in invalid)
    if len(cleaned) > 31:
        cleaned = cleaned[:31]
    return cleaned or 'Sheet'


def copy_sheet_from_template(template_path: str, template_sheet: str, dest_wb, new_title: str = None):
    """Copy a sheet named `template_sheet` from `template_path` into the openpyxl `dest_wb`.

    Returns the new worksheet object.
    """
    tpl_wb = load_workbook(template_path, data_only=False)
    if template_sheet not in tpl_wb.sheetnames:
        raise ValueError(f"Template sheet '{template_sheet}' not found in {template_path}")

    src = tpl_wb[template_sheet]

    title = new_title or src.title
    title = _sanitize_sheet_name(title)
    base = title
    i = 1
    while title in dest_wb.sheetnames:
        title = f"{base}_{i}"
        if len(title) > 31:
            title = title[:31]
        i += 1

    dst = dest_wb.create_sheet(title)

    # copy column widths
    _copy_column_widths(src, dst)
    _copy_row_heights(src, dst)

    # copy merged cells
    for merged in src.merged_cells.ranges:
        try:
            dst.merge_cells(str(merged))
        except Exception:
            pass

    # copy cells (value + style)
    for row in src.iter_rows():
        for cell in row:
            if isinstance(cell, MergedCell):
                continue
            new_cell = dst.cell(row=cell.row, column=cell.col_idx, value=cell.value)
            if cell.has_style:
                try:
                    new_cell._style = copy(cell._style)
                    new_cell.font = copy(cell.font)
                    new_cell.border = copy(cell.border)
                    new_cell.fill = copy(cell.fill)
                    new_cell.number_format = cell.number_format
                    new_cell.protection = copy(cell.protection)
                    new_cell.alignment = copy(cell.alignment)
                except Exception:
                    # ignore style copy errors
                    pass

    # copy row dimension heights already done; copy sheet view settings
    try:
        dst.sheet_view = src.sheet_view
    except Exception:
        pass

    return dst

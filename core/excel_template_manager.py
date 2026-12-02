"""
core/excel_template_manager.py
Utilities to copy a template sheet from an external workbook into a destination openpyxl Workbook.
Currently uses openpyxl to copy cells, styles, merges and column widths. Designed for Windows Excel COM
copy fallback in future (xlwings) but not required for basic style fidelity.
"""
from copy import copy

import logging

from openpyxl import load_workbook
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter

logger = logging.getLogger(__name__)


def _copy_column_widths(src_ws, dst_ws):
    failed = 0
    for col, dim in src_ws.column_dimensions.items():
        try:
            dst_ws.column_dimensions[col].width = dim.width
        except Exception:
            failed += 1
    if failed:
        logger.warning("No se copiaron %s anchos de columna de la plantilla", failed)


def _copy_row_heights(src_ws, dst_ws):
    failed = 0
    for idx, dim in src_ws.row_dimensions.items():
        try:
            dst_ws.row_dimensions[idx].height = dim.height
        except Exception:
            failed += 1
    if failed:
        logger.warning("No se copiaron %s altos de fila de la plantilla", failed)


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
    merge_failures = 0
    for merged in src.merged_cells.ranges:
        try:
            dst.merge_cells(str(merged))
        except Exception:
            merge_failures += 1
    if merge_failures:
        logger.warning("No se copiaron %s celdas combinadas de la plantilla", merge_failures)

    # copy cells (value + style)
    style_failures = 0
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
                    style_failures += 1
    if style_failures:
        logger.warning("No se copiaron los estilos de %s celdas de la plantilla", style_failures)

    # copy row dimension heights already done; copy sheet view settings
    try:
        src_view = src.sheet_view
        dst_view = dst.sheet_view
        for attr in (
            "showGridLines", "showRowColHeaders", "showColumnHeaders",
            "zoomScale", "zoomScaleNormal", "rightToLeft", "tabSelected",
        ):
            value = getattr(src_view, attr, None)
            if value is not None:
                setattr(dst_view, attr, value)
    except Exception:
        logger.warning("No se pudo copiar la vista de hoja de la plantilla", exc_info=True)

    return dst

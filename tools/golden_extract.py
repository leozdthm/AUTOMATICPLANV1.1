# -*- coding: utf-8 -*-
"""Extrae el golden de calculo desde el libro de licitacion.

Genera tools/golden/hato_rincon.json con:
  - parametros globales (AIU, tasa, TRM)
  - pools de indirectos
  - las 15 filas del 3. RESUMEN con sus valores esperados
  - los items de las 4 secciones del Base Bid con sus valores esperados

Uso:  .\\.venv\\Scripts\\python.exe tools\\golden_extract.py
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpyxl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "0-Hato Rincon HAP 83012(CL-3-6-26).xlsx")
OUT = os.path.join(ROOT, "tools", "golden", "hato_rincon.json")

# Grupos de reparto del pool de equipos en el 3. RESUMEN.
# Cada grupo abarca TODAS las filas de su bid option, no solo las que llevan
# linea de equipo: O7=SUM(N7:N9), O16=SUM(N16:N20), O26=SUM(N26:N28).
EQUIPMENT_GROUPS = {
    7: "BB", 8: "BB", 9: "BB", 10: "BB",
    16: "BO2", 17: "BO2", 18: "BO2", 19: "BO2", 20: "BO2",
    26: "BO4", 27: "BO4", 28: "BO4", 29: "BO4",
}
TRANSPORT_PCT = {9: 0.5, 18: 0.35, 28: 0.15}


def _norm(text):
    import unicodedata
    text = unicodedata.normalize("NFKD", str(text).casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def sheet_by_prefix(wb, prefix):
    """Busca una hoja cuyo nombre empiece por el prefijo, ignorando tildes.

    Se exige que el nombre empiece por el prefijo completo (p. ej. ``8. personal``)
    para no confundir ``8. PERSONAL (2)`` con ``8.0 BO2 Vertical Const.``.
    """
    key = _norm(prefix)
    for name in wb.sheetnames:
        if _norm(name).strip().startswith(key):
            return name
    raise KeyError(prefix)


def is_formula(value):
    return isinstance(value, str) and value.startswith("=")


def num(value, default=0.0):
    return float(value) if isinstance(value, (int, float)) else default


def main():
    wf = openpyxl.load_workbook(SRC, data_only=False)
    wv = openpyxl.load_workbook(SRC, data_only=True)

    res_f = wf["3. RESUMEN"]
    res_v = wv["3. RESUMEN"]

    pools = {
        "labor": num(wv[sheet_by_prefix(wv, "8. PERSONAL")]["H25"].value),
        "design": num(wv[sheet_by_prefix(wv, "11. GASTOS")]["C7"].value),
        "field": num(wv[sheet_by_prefix(wv, "12. ADMINISTR")]["F47"].value),
        "office": num(wv[sheet_by_prefix(wv, "7. MAT")]["G18"].value),
        "equipment": num(wv[sheet_by_prefix(wv, "9. EQUIPOS")]["E31"].value),
        "transport": num(wv[sheet_by_prefix(wv, "10. TRANSPORTE")]["E15"].value),
    }

    params = {
        "aiu_pct": num(res_v["D36"].value, 0.15),
        "trm": num(res_v["D38"].value, 1.0),
        "loan_rate": num(res_v["D40"].value, 0.015),
        "fin_pct": 0.5,
        "months": 4,
    }

    sections = []
    for row in range(6, 32):
        label = res_v.cell(row, 3).value
        k_val = res_v.cell(row, 11).value
        if not label or not isinstance(k_val, (int, float)):
            continue

        f_val = num(res_v.cell(row, 6).value)
        g_val = num(res_v.cell(row, 7).value)
        n_val = num(res_v.cell(row, 14).value)

        allocates = any(is_formula(res_f.cell(row, c).value) for c in (4, 8, 9, 10))
        equipment = is_formula(res_f.cell(row, 5).value)

        f_formula = res_f.cell(row, 6).value
        sheet_name = None
        if is_formula(f_formula):
            m = re.match(r"^=\+?'([^']+)'!", f_formula) or re.match(r"^='([^']+)'!", f_formula)
            if m:
                sheet_name = m.group(1)

        section = {
            "row": row,
            "label": str(label),
            "bid": _bid_for_row(res_v, row),
            "materials_net": f_val,
            "transport": g_val,
            "allocates": allocates,
            "equipment": equipment,
            "equipment_group": EQUIPMENT_GROUPS.get(row),
            "transport_pct": TRANSPORT_PCT.get(row),
            "sheet": sheet_name,
            "expected": {"participation": n_val, "total": float(k_val)},
            "items": [],
        }

        if sheet_name and row <= 10:
            section["items"] = _extract_items(wf, wv, sheet_name)
            section["expected"]["sum_n"] = sum(
                item["expected"]["subtotal"] for item in section["items"]
            )
            section["expected"]["item_count"] = len(section["items"])

        sections.append(section)

    base_bid_label = next((s["bid"] for s in sections if s["row"] == 7), "Base Bid")
    golden = {
        "source": os.path.basename(SRC),
        "params": params,
        "pools": pools,
        "sections": sections,
        "expected": {
            "m32": num(res_v["M32"].value),
            "base_bid_label": base_bid_label,
            "base_bid_total": sum(
                s["expected"]["total"] for s in sections if s["bid"] == base_bid_label
            ),
            "grand_total": num(res_v["K34"].value),
        },
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(golden, fh, ensure_ascii=False, indent=2)

    print(f"golden -> {OUT}")
    print(f"secciones: {len(sections)}  |  items Base Bid: {sum(len(s['items']) for s in sections)}")
    print(f"pools: {pools}")
    print(f"M32={golden['expected']['m32']:.2f}  base={golden['expected']['base_bid_total']:.2f}  total={golden['expected']['grand_total']:.2f}")
    for s in sections:
        if s["items"]:
            sum_n = s["expected"]["sum_n"]
            quirk = sum_n - s["materials_net"]
            print(f"  {s['label'][:34]:<34} items={len(s['items']):>3}  O4={s['materials_net']:>12,.2f}  K={s['expected']['total']:>12,.2f}")
            if abs(quirk) > 0.01:
                print(f"      aviso: suma de N - O4 = {quirk:+,.2f} (formula O distinta en el libro)")


def _bid_for_row(ws, row):
    bid = None
    for r in range(row, 5, -1):
        label = ws.cell(r, 3).value
        if label and ws.cell(r, 11).value is None:
            bid = str(label)
            break
    return bid or "Base Bid"


def _extract_items(wf, wv, sheet_name):
    ws_f = wf[sheet_name]
    ws_v = wv[sheet_name]

    rango = _total_range(ws_f)
    if not rango:
        return []
    first, last = rango

    items = []
    for row in range(first, last + 1):
        formula = ws_f.cell(row, 6).value
        if not (is_formula(formula) and re.fullmatch(rf"=E{row}\*D{row}", formula.replace(" ", ""))):
            continue
        e_val = ws_v.cell(row, 5).value
        d_val = ws_v.cell(row, 4).value
        if not isinstance(e_val, (int, float)) or not isinstance(d_val, (int, float)):
            continue
        o_formula = ws_f.cell(row, 15).value
        o_val = ws_v.cell(row, 15).value
        # El libro tiene filas donde VR FINAL no es N/TRM. Se respeta el valor
        # del libro como override manual del precio final.
        override = None
        if not (is_formula(o_formula) and "N" in str(o_formula).upper()):
            if isinstance(o_val, (int, float)):
                override = float(o_val)
        items.append({
            "row": row,
            "unit_cost": float(e_val),
            "quantity": float(d_val),
            "aiu_pct": num(ws_v.cell(row, 7).value, 0.15),
            "fin_pct": num(ws_v.cell(row, 9).value, 0.5),
            "loan_rate": num(ws_v.cell(row, 11).value, 0.015),
            "months": int(num(ws_v.cell(row, 12).value, 4)),
            "final_override": override,
            "expected": {
                "cd": num(ws_v.cell(row, 6).value),
                "aiu": num(ws_v.cell(row, 8).value),
                "fin_base": num(ws_v.cell(row, 10).value),
                "fin_cost": num(ws_v.cell(row, 13).value),
                "subtotal": num(ws_v.cell(row, 14).value),
                "final": num(o_val),
            },
        })
    return items


def _total_range(ws_f):
    """Rango de filas de items que alimentan el total O4 de la hoja de seccion.

    O4 puede ser un SUBTOTAL sobre un rango, o una suma de subtotales por
    capitulo (Vertical Construction). En ese caso se toma la union de los
    rangos referenciados, no ``max_row``: hay hojas con bloques ajenos al total.
    """
    formula = ws_f["O4"].value
    if not is_formula(formula):
        return None
    match = re.search(r"O(\d+):O(\d+)", formula)
    if match:
        return int(match.group(1)), int(match.group(2))

    cells = [int(c) for c in re.findall(r"O(\d+)", formula)]
    if "+" not in formula or not cells:
        return None

    starts, ends = [], []
    for cell in cells:
        sub = ws_f[f"O{cell}"].value
        if not is_formula(sub):
            continue
        sub_range = re.search(r"O(\d+):O(\d+)", sub)
        if sub_range:
            starts.append(int(sub_range.group(1)))
            ends.append(int(sub_range.group(2)))
            continue
        single = re.search(r"O(\d+)", sub)
        if single:
            starts.append(int(single.group(1)))
            ends.append(int(single.group(1)))
    if starts:
        return min(starts), max(ends)
    return min(cells), max(cells)


if __name__ == "__main__":
    main()

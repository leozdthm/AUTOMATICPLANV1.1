"""Motor unico de calculo de costos (V1.1).

Reemplaza la logica dispersa entre ``core/calculator.py``, ``section_view`` y
``excel_exporter``. Es puro: no toca Tkinter, ni Excel, ni disco.

Cadena de calculo (identica al libro de licitacion):

    CD      = unit_cost * quantity
    AIU     = ROUNDUP(CD * aiu_pct, 0)          <- redondeo hacia arriba a entero
    FinBase = CD * fin_pct
    Fin     = FinBase * loan_rate * months
    Neto    = (CD + AIU + Fin) / trm            <- "VR FINAL" de la hoja de seccion
    Total   = Neto + indirectos prorrateados    <- "K" del 3. RESUMEN

Los indirectos (labor, diseno, administracion, campamento, equipos y transporte)
se reparten por participacion de materiales, igual que el resumen del cliente.
"""

from __future__ import annotations

import math

DEFAULTS = {
    "aiu_pct": 0.15,
    "fin_pct": 0.5,
    "loan_rate": 0.015,
    "loan_months": 4,
    "trm": 1.0,
}

# Epsilon para que ROUNDUP no salte un entero por error de coma flotante.
_EPS = 1e-9


def round_up(value: float, digits: int = 0) -> float:
    """ROUNDUP de Excel para valores positivos (redondeo hacia arriba)."""
    factor = 10 ** digits
    scaled = value * factor
    nearest = round(scaled)
    if abs(scaled - nearest) < _EPS:
        scaled = nearest
    return math.ceil(scaled) / factor


def calc_item(
    unit_cost: float,
    quantity: float,
    aiu_pct: float | None = None,
    fin_pct: float | None = None,
    loan_rate: float | None = None,
    months: int | None = None,
    trm: float | None = None,
    final_override: float | None = None,
) -> dict:
    """Calcula un item. Los ``None`` toman el valor por defecto de ``DEFAULTS``.

    ``final_override`` permite fijar el precio final de un item concreto,
    ignorando AIU/financiacion/TRM. Sirve para replicar libros historicos con
    precios negociados y para la edicion manual del usuario.
    """
    aiu_pct = DEFAULTS["aiu_pct"] if aiu_pct is None else aiu_pct
    fin_pct = DEFAULTS["fin_pct"] if fin_pct is None else fin_pct
    loan_rate = DEFAULTS["loan_rate"] if loan_rate is None else loan_rate
    months = DEFAULTS["loan_months"] if months is None else months
    trm = DEFAULTS["trm"] if trm is None else trm

    c_directo = float(unit_cost) * float(quantity)
    aiu_val = round_up(c_directo * aiu_pct, 0)
    fin_base = c_directo * fin_pct
    fin_cost = fin_base * loan_rate * months
    subtotal = c_directo + aiu_val + fin_cost
    final = subtotal / trm if trm else subtotal
    if final_override is not None:
        final = float(final_override)

    return {
        "c_directo": c_directo,
        "aiu_val": aiu_val,
        "fin_base": fin_base,
        "fin_cost": fin_cost,
        "subtotal": subtotal,
        "final": final,
    }


def calc_section(items: list[dict], **params) -> dict:
    """Calcula todos los items de una seccion y su total neto (bucket materiales).

    Cada item puede traer ``fin_pct`` y ``months`` propios. Se usan solo para
    reproducir libros historicos; la app usa siempre los parametros del proyecto.
    """
    rows = []
    totals = {"cd": 0.0, "aiu": 0.0, "fin": 0.0, "final": 0.0}

    for item in items:
        calc = calc_item(
            item.get("unit_cost", item.get("unit_cost_pdf", 0.0)),
            item.get("quantity", 0.0),
            aiu_pct=item.get("aiu_pct", params.get("aiu_pct")),
            fin_pct=item.get("fin_pct", params.get("fin_pct")),
            loan_rate=item.get("loan_rate", params.get("loan_rate")),
            months=item.get("months", params.get("loan_months")),
            trm=params.get("trm"),
            final_override=item.get("final_override"),
        )
        rows.append({**item, "calc": calc})
        totals["cd"] += calc["c_directo"]
        totals["aiu"] += calc["aiu_val"]
        totals["fin"] += calc["fin_cost"]
        totals["final"] += calc["final"]

    totals["net_total"] = totals["final"]
    return {"items": rows, "totals": totals}


def allocate_overheads(
    sections: list[dict],
    pools: dict,
    params: dict | None = None,
) -> list[dict]:
    """Reparte los pools de indirectos y devuelve el precio real de cada seccion.

    ``sections``: cada una con
        id, bid, materials_net (O4), transport (G), allocates (bool),
        equipment (bool), equipment_group (str|None), transport_pct (float|None).

    ``pools``: labor, design, field, office, equipment, transport.

    Base de reparto: ``materials_net + transport`` de las secciones que asignan
    indirectos. Las secciones de diseno/mobiliario (``allocates=False``) valen
    su neto y no participan del reparto, igual que en el libro.
    """
    params = params or {}
    trm = DEFAULTS["trm"] if params.get("trm") is None else params["trm"]

    base = 0.0
    for section in sections:
        if section.get("allocates", True):
            base += section.get("materials_net", 0.0) + section.get("transport", 0.0)

    rows = []
    for section in sections:
        materials = section.get("materials_net", 0.0)
        transport_value = section.get("transport", 0.0)
        allocates = section.get("allocates", True)

        participation = ((materials + transport_value) / base) if (allocates and base) else 0.0

        row = {
            "id": section.get("id"),
            "bid": section.get("bid"),
            "materials_net": materials,
            "participation": participation,
            "labor": 0.0,
            "equipment": 0.0,
            "transport": transport_value,
            "design": 0.0,
            "field": 0.0,
            "office": 0.0,
            "equipment_group": section.get("equipment_group"),
        }

        if allocates:
            row["labor"] = pools.get("labor", 0.0) * participation
            row["design"] = pools.get("design", 0.0) * participation
            row["field"] = pools.get("field", 0.0) * participation
            row["office"] = pools.get("office", 0.0) * participation

            if section.get("transport_pct") is not None:
                row["transport"] = pools.get("transport", 0.0) * section["transport_pct"]

        row["total"] = (
            row["materials_net"] + row["labor"] + row["equipment"]
            + row["transport"] + row["design"] + row["field"] + row["office"]
        )
        row["total"] = row["total"] / trm if trm else row["total"]
        rows.append(row)

    # Segunda pasada: equipos.
    # El libro asigna el pool una sola vez por grupo (3. RESUMEN: E9=pool*O7,
    # E18=pool*O16, E28=pool*O26) a la linea de equipo del grupo. El peso del
    # grupo incluye todas sus filas, aunque algunas no lleven equipo (p. ej. la
    # seccion Electrical dentro de BO2).
    group_weights: dict[str, float] = {}
    for row in rows:
        group = row.get("equipment_group")
        if group:
            group_weights[group] = group_weights.get(group, 0.0) + row["participation"]

    # Peso interno: si un grupo tuviera mas de una linea de equipo, se reparte
    # por materiales para no duplicar el pool.
    equipment_weights: dict[str, float] = {}
    for row, section in zip(rows, sections):
        if section.get("equipment"):
            group = row.get("equipment_group") or f"row{id(row)}"
            equipment_weights[group] = equipment_weights.get(group, 0.0) + max(row["materials_net"], 0.0)

    equipment_pool = pools.get("equipment", 0.0)
    for row, section in zip(rows, sections):
        if not section.get("equipment"):
            continue
        group = row.get("equipment_group")
        if group:
            group_total = equipment_pool * group_weights.get(group, 0.0)
            share = max(row["materials_net"], 0.0) / (equipment_weights.get(group) or 1.0)
        else:
            group_total = equipment_pool
            share = row["participation"]
        row["equipment"] = group_total * share
        row["total"] = (
            row["materials_net"] + row["labor"] + row["equipment"]
            + row["transport"] + row["design"] + row["field"] + row["office"]
        )
        row["total"] = row["total"] / trm if trm else row["total"]

    return rows


def build_bid_schedule(rows: list[dict]) -> dict:
    """Agrupa las secciones por bid option y suma sus totales."""
    bids: list[dict] = []
    index: dict[str, dict] = {}

    for row in rows:
        name = row.get("bid") or "Base Bid"
        if name not in index:
            index[name] = {"name": name, "sections": [], "total": 0.0}
            bids.append(index[name])
        index[name]["sections"].append(row)
        index[name]["total"] += row.get("total", 0.0)

    return {
        "bids": bids,
        "grand_total": sum(bid["total"] for bid in bids),
    }

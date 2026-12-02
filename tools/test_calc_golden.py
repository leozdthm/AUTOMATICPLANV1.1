# -*- coding: utf-8 -*-
"""Valida core/calc_engine.py contra el libro de licitacion (golden file).

Uso:  .\\.venv\\Scripts\\python.exe tools\\test_calc_golden.py

Compara:
  1. Aritmetica por item (CD, AIU, financiacion, subtotal, VR FINAL)
  2. Total neto de cada seccion del Base Bid (O4)
  3. Prorrateo de indirectos: participacion y precio real K de las 15 secciones
  4. Totales por bid y total general
  5. Adaptador Calculator (UI/exportador) contra el mismo golden
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.calc_engine import allocate_overheads, build_bid_schedule, calc_section
from core.calculator import Calculator

GOLDEN = os.path.join(ROOT, "tools", "golden", "hato_rincon.json")
MONEY_TOL = 0.011
REL_TOL = 1e-9

errors: list[str] = []


def check(label, got, want, tol=MONEY_TOL):
    if abs(got - want) > tol:
        errors.append(f"{label}: motor={got:,.4f} libro={want:,.4f} diff={got - want:+,.4f}")


def main():
    with open(GOLDEN, "r", encoding="utf-8") as fh:
        golden = json.load(fh)

    params = golden["params"]
    common = {
        "aiu_pct": params["aiu_pct"],
        "loan_rate": params["loan_rate"],
        "loan_months": params["months"],
        "trm": params["trm"],
        "fin_pct": params["fin_pct"],
    }

    # 1 y 2: aritmetica por item y total neto de seccion
    for section in golden["sections"]:
        if not section["items"]:
            continue
        result = calc_section(section["items"], **common)
        for item, row in zip(section["items"], result["items"]):
            exp = item["expected"]
            tag = f"{section['label'][:22]} fila {item['row']}"
            check(f"{tag} CD", row["calc"]["c_directo"], exp["cd"])
            check(f"{tag} AIU", row["calc"]["aiu_val"], exp["aiu"])
            check(f"{tag} FinBase", row["calc"]["fin_base"], exp["fin_base"])
            check(f"{tag} Fin", row["calc"]["fin_cost"], exp["fin_cost"])
            check(f"{tag} Subtotal", row["calc"]["subtotal"], exp["subtotal"])
            check(f"{tag} VR Final", row["calc"]["final"], exp["final"])
        check(f"{section['label'][:22]} O4", result["totals"]["net_total"], section["materials_net"])

    # 3: prorrateo de indirectos sobre las 15 secciones del resumen
    rows_in = []
    for section in golden["sections"]:
        rows_in.append({
            "id": f"row{section['row']}",
            "bid": section["bid"],
            "materials_net": section["materials_net"],
            "transport": section["transport"],
            "allocates": section["allocates"],
            "equipment": section["equipment"],
            "equipment_group": section["equipment_group"],
            "transport_pct": section["transport_pct"],
        })

    allocated = allocate_overheads(rows_in, golden["pools"], {"trm": params["trm"]})
    for section, row in zip(golden["sections"], allocated):
        exp = section["expected"]
        tag = section["label"][:26]
        if exp["participation"]:
            if abs(row["participation"] - exp["participation"]) > REL_TOL * max(1.0, abs(exp["participation"])):
                errors.append(f"{tag} participacion: motor={row['participation']:.10f} libro={exp['participation']:.10f}")
        check(f"{tag} K", row["total"], exp["total"])
        if not section["allocates"]:
            check(f"{tag} pasa directo", row["total"], section["materials_net"])

    # 4: totales por bid y total general
    schedule = build_bid_schedule(allocated)
    base = golden["expected"]["base_bid_label"]
    base_total = next((b["total"] for b in schedule["bids"] if b["name"] == base), 0.0)
    check("Total Base Bid", base_total, golden["expected"]["base_bid_total"])
    check("Total general", schedule["grand_total"], golden["expected"]["grand_total"])

    # 5: el adaptador que usan la UI y el exportador debe dar lo mismo
    calculator = Calculator(
        params["aiu_pct"], params["fin_pct"],
        params["loan_rate"], params["months"], params["trm"],
    )
    for section in golden["sections"]:
        if not section["items"]:
            continue
        tag = f"Calculator {section['label'][:20]}"
        st = calculator.calc_section_totals(section["items"])
        check(f"{tag} O4", st["total_final"], section["materials_net"])

        first = section["items"][0]
        got = calculator.calc_item(
            first["unit_cost"], first["quantity"],
            final_override=first.get("final_override"),
            aiu_pct=first.get("aiu_pct"),
            fin_pct=first.get("fin_pct"),
            loan_rate=first.get("loan_rate"),
            loan_months=first.get("months"),
        )
        check(f"{tag} item final", got["final"], first["expected"]["final"])

    if errors:
        print(f"FAIL - {len(errors)} diferencias")
        for line in errors[:40]:
            print("  -", line)
        if len(errors) > 40:
            print(f"  ... y {len(errors) - 40} mas")
        return 1

    print("PASS - el motor reproduce el libro")
    for bid in schedule["bids"]:
        print(f"  {bid['name'][:44]:<44} {bid['total']:>14,.2f}")
    print(f"  {'TOTAL GENERAL':<44} {schedule['grand_total']:>14,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

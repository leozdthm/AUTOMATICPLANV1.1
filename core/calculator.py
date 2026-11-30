class Calculator:
    def __init__(self, aiu_pct: float = 0.15, fin_pct: float = 0.5,
                 loan_rate: float = 0.015, loan_months: int = 4):
        self.aiu_pct = aiu_pct
        self.fin_pct = fin_pct
        self.loan_rate = loan_rate
        self.loan_months = loan_months

    def calc_item(self, unit_cost: float, quantity: float) -> dict:
        c_directo = round(unit_cost * quantity, 4)
        aiu_val = round(c_directo * self.aiu_pct, 4)
        fin_base = round(c_directo * self.fin_pct, 4)
        fin_cost = round(fin_base * self.loan_rate * self.loan_months, 4)
        subtotal = round(c_directo + aiu_val + fin_cost, 4)

        return {
            "unit_cost": unit_cost,
            "quantity": quantity,
            "c_directo": c_directo,
            "aiu_val": aiu_val,
            "fin_base": fin_base,
            "fin_cost": fin_cost,
            "subtotal": subtotal
        }

    def calc_section_totals(self, items: list) -> dict:
        total_cd = 0
        total_aiu = 0
        total_fin = 0
        total_final = 0

        for item in items:
            calc = self.calc_item(
                item.get("unit_cost", 0),
                item.get("quantity", 0)
            )
            total_cd += calc["c_directo"]
            total_aiu += calc["aiu_val"]
            total_fin += calc["fin_cost"]
            total_final += calc["subtotal"]

        return {
            "total_cd": round(total_cd, 2),
            "total_aiu": round(total_aiu, 2),
            "total_fin": round(total_fin, 2),
            "total_final": round(total_final, 2)
        }

    def calc_project_totals(self, sections: dict) -> dict:
        grand_cd = 0
        grand_aiu = 0
        grand_fin = 0
        grand_total = 0

        section_totals = {}
        for section_name, items in sections.items():
            st = self.calc_section_totals(items)
            section_totals[section_name] = st
            grand_cd += st["total_cd"]
            grand_aiu += st["total_aiu"]
            grand_fin += st["total_fin"]
            grand_total += st["total_final"]

        return {
            "section_totals": section_totals,
            "grand_cd": round(grand_cd, 2),
            "grand_aiu": round(grand_aiu, 2),
            "grand_fin": round(grand_fin, 2),
            "grand_total": round(grand_total, 2)
        }

    def update_params(self, aiu_pct=None, fin_pct=None,
                      loan_rate=None, loan_months=None):
        if aiu_pct is not None:
            self.aiu_pct = aiu_pct
        if fin_pct is not None:
            self.fin_pct = fin_pct
        if loan_rate is not None:
            self.loan_rate = loan_rate
        if loan_months is not None:
            self.loan_months = loan_months

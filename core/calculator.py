"""Adaptador de cálculo para la UI y el exportador.

La logica de negocio vive en ``core/calc_engine.py``. Esta clase conserva la
API historica (``calc_item``, ``calc_section_totals``, ``calc_project_totals``)
para no romper llamadas existentes, pero delega todo en el motor unico.
"""

from core.calc_engine import calc_item as _engine_calc_item
from core.calc_engine import calc_section as _engine_calc_section


class Calculator:
    def __init__(self, aiu_pct: float = 0.15, fin_pct: float = 0.5,
                 loan_rate: float = 0.015, loan_months: int = 4,
                 trm: float = 1.0):
        self.aiu_pct = aiu_pct
        self.fin_pct = fin_pct
        self.loan_rate = loan_rate
        self.loan_months = loan_months
        self.trm = trm

    def calc_item(self, unit_cost: float, quantity: float,
                  final_override: float | None = None,
                  aiu_pct: float | None = None,
                  fin_pct: float | None = None,
                  loan_rate: float | None = None,
                  loan_months: int | None = None) -> dict:
        """Calcula un item con los parametros del proyecto.

        Los argumentos opcionales permiten que un item puntual use otra tasa,
        otro porcentaje de financiacion o un precio final manual.
        """
        result = _engine_calc_item(
            unit_cost,
            quantity,
            aiu_pct=self.aiu_pct if aiu_pct is None else aiu_pct,
            fin_pct=self.fin_pct if fin_pct is None else fin_pct,
            loan_rate=self.loan_rate if loan_rate is None else loan_rate,
            months=self.loan_months if loan_months is None else loan_months,
            trm=self.trm,
            final_override=final_override,
        )
        return {
            "unit_cost": unit_cost,
            "quantity": quantity,
            **result,
        }

    def calc_section_totals(self, items: list) -> dict:
        """Totales de una seccion. Respeta overrides por item del motor."""
        result = _engine_calc_section(
            items,
            aiu_pct=self.aiu_pct,
            fin_pct=self.fin_pct,
            loan_rate=self.loan_rate,
            loan_months=self.loan_months,
            trm=self.trm,
        )
        totals = result["totals"]
        return {
            "total_cd": round(totals["cd"], 2),
            "total_aiu": round(totals["aiu"], 2),
            "total_fin": round(totals["fin"], 2),
            "total_final": round(totals["final"], 2),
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
                      loan_rate=None, loan_months=None, trm=None):
        if aiu_pct is not None:
            self.aiu_pct = aiu_pct
        if fin_pct is not None:
            self.fin_pct = fin_pct
        if loan_rate is not None:
            self.loan_rate = loan_rate
        if loan_months is not None:
            self.loan_months = loan_months
        if trm is not None:
            self.trm = trm

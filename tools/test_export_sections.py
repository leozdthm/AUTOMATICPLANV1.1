from core.project_state import ProjectState
from core.calculator import Calculator
from core.excel_exporter import export_to_excel
from openpyxl import load_workbook
import os

p = ProjectState()
# Replace default sections with the three the user mentioned
p.sections = [
    {"id": "bb_clearing", "bid": "Base Bid", "label": "Clearing & Grubbing", "num": "1.0"},
    {"id": "bb_sitework", "bid": "Base Bid", "label": "Site Work", "num": "2.0"},
    {"id": "mat_campament", "bid": "Base Bid", "label": "MAT CAMPAMENT", "num": "3.0"},
]
# Ensure items dict has entries for each section
p.items = {s['id']: [] for s in p.sections}
# Add one item to first two sections, leave MAT empty to test inclusion
p.add_item('bb_clearing', {'description':'Excavation','unit':'m3','unit_cost':10.0,'quantity':5.0})
p.add_item('bb_sitework', {'description':'Gravel','unit':'m3','unit_cost':20.0,'quantity':2.0})

calc = Calculator(p.aiu_pct, p.fin_pct, p.loan_rate, p.loan_months)
out = os.path.join('data','out_test_sections.xlsx')
export_to_excel(p, calc, out)
wb = load_workbook(out)
print(wb.sheetnames)

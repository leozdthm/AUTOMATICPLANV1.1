# -*- coding: utf-8 -*-
"""Valida que el contrato y la orden del resumen oficial sean configurables.

Sin UI: construye la hoja ``Bidding SCH Client`` en memoria y revisa las celdas
F1/F2, y comprueba que ``ProjectState`` persiste los dos campos.

Uso:
    .\\.venv\\Scripts\\python.exe tools\\test_export_header.py
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.calculator import Calculator  # noqa: E402
from core.excel_exporter import _build_resumen_oficial  # noqa: E402
from core.project_state import ProjectState  # noqa: E402


def _header(project):
    wb = Workbook()
    wb.remove(wb.active)
    calc = Calculator(project.aiu_pct, project.fin_pct,
                      project.loan_rate, project.loan_months)
    _build_resumen_oficial(wb, project, calc)
    ws = wb["Bidding SCH Client"]
    return ws["F1"].value, ws["F2"].value


class ExportHeaderTest(unittest.TestCase):
    def test_defaults_preserve_historical_values(self):
        self.assertEqual(_header(ProjectState()), ("W9127826SA002", "SBA27001"))

    def test_project_values_override_header(self):
        project = ProjectState()
        project.contract_number = "W9127826SA003"
        project.order_ref = "SBH25002"
        self.assertEqual(_header(project), ("W9127826SA003", "SBH25002"))

    def test_empty_values_fall_back_to_defaults(self):
        project = ProjectState()
        project.contract_number = ""
        project.order_ref = ""
        self.assertEqual(_header(project), ("W9127826SA002", "SBA27001"))

    def test_contract_fields_survive_save_load(self):
        project = ProjectState()
        project.contract_number = "W9127826SA003"
        project.order_ref = "SBH25002"
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "proyecto.apjson")
            project.save(path)
            loaded = ProjectState()
            self.assertTrue(loaded.load(path))
        self.assertEqual(loaded.contract_number, "W9127826SA003")
        self.assertEqual(loaded.order_ref, "SBH25002")


if __name__ == "__main__":
    unittest.main(verbosity=2)

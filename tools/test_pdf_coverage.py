# -*- coding: utf-8 -*-
"""Valida la cobertura PDF por item plantilla sin depender del PDF real.

Usa ``tools/fixtures/coverage_sample.pdf``, un PDF sintetico de 20 filas con
precios US, ES y enteros. El test copia el fixture a un directorio temporal
para que ``PDFEngine`` cree alli su cache y no ensucie el repositorio.

Uso:
    .\\.venv\\Scripts\\python.exe tools\\test_pdf_coverage.py
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.pdf_coverage import (  # noqa: E402
    MATCH_SCORE_THRESHOLD,
    check_section_coverage,
    match_template_item,
)
from core.pdf_engine import PDFEngine  # noqa: E402

FIXTURE = ROOT / "tools" / "fixtures" / "coverage_sample.pdf"

# (page_code, precio esperado, descripcion esperada)
CLEARING_EXPECTED = [
    (1, 1234.56, "LIMPIEZA MANUAL DE TERRENO PARA REPLANTEO"),
    (2, 1234.56, "LIMPIEZA Y DESARRAIGUE"),
    (3, 45.0, "EXCAVACION COMUN CON RETROEXCAVADORA"),
    (4, 23.5, "RELLENO COMPACTADO CON MATERIAL SELECTO"),
]

SITEWORK_EXPECTED = [
    (5, 12.75, "REPLANTEO Y DEMARCACION"),
    (6, 35.0, "EXCAVACION MANUAL"),
    (4, 23.5, "RELLENO COMPACTADO CON MATERIAL SELECTO"),
    (7, 2500.0, "SUBBASE GRANULAR"),
    (8, 185.4, "CONCRETO DE 3000 psi (HECHO EN SITIO)"),
]


class PDFCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not FIXTURE.exists():
            raise RuntimeError(
                f"Falta el fixture {FIXTURE}. "
                "Generalo con tools/fixtures/make_coverage_pdf.py"
            )
        cls._tmp = tempfile.TemporaryDirectory()
        pdf_copy = Path(cls._tmp.name) / "coverage_sample.pdf"
        shutil.copyfile(FIXTURE, pdf_copy)
        cls.engine = PDFEngine()
        if not cls.engine.load_pdf(str(pdf_copy)):
            raise RuntimeError("PDFEngine no pudo extraer el fixture sintetico")

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_fixture_has_twenty_rows(self):
        self.assertEqual(len(self.engine.items), 20)

    def test_price_formats_are_parsed(self):
        by_page = {item["page"]: item["unit_cost"] for item in self.engine.items}
        self.assertAlmostEqual(by_page[1], 1234.56)   # US: 1,234.56
        self.assertAlmostEqual(by_page[2], 1234.56)   # ES: 1.234,56
        self.assertAlmostEqual(by_page[3], 45.0)      # entero
        self.assertAlmostEqual(by_page[7], 2500.0)    # US con .00

    def _assert_coverage(self, section_id, expected):
        results = check_section_coverage(section_id, self.engine.items)
        self.assertEqual(len(results), len(expected))
        for index, (result, (page, price, description)) in enumerate(
            zip(results, expected), start=1
        ):
            with self.subTest(section=section_id, item=index):
                self.assertTrue(result["found"])
                self.assertEqual(result["page"], page)
                self.assertAlmostEqual(result["price"], price)
                self.assertEqual(result["description_matched"], description)
                self.assertGreaterEqual(result["match_score"], MATCH_SCORE_THRESHOLD)

    def test_clearing_coverage(self):
        self._assert_coverage("bb_clearing", CLEARING_EXPECTED)

    def test_sitework_coverage(self):
        self._assert_coverage("bb_sitework", SITEWORK_EXPECTED)

    def test_false_positive_is_visible_with_low_score(self):
        # "REPLANTEO TOPOGRAFICO..." comparte "replanteo", pero no es el item
        # de demarcacion. Debe aparecer con score bajo, no devolver found=False.
        result = match_template_item(
            {"search_hint": "replanteo demarcacion"},
            [{
                "description": "REPLANTEO TOPOGRAFICO CON ESTACION TOTAL",
                "unit_cost": 9.99,
                "page": 9,
            }],
        )
        self.assertTrue(result["found"])
        self.assertLess(result["match_score"], MATCH_SCORE_THRESHOLD)
        self.assertIn("TOPOGRAFICO", result["description_matched"])

    def test_no_overlap_is_not_found(self):
        result = match_template_item(
            {"search_hint": "replanteo demarcacion"},
            [{"description": "ACERO DE REFUERZO", "unit_cost": 1.85, "page": 11}],
        )
        self.assertFalse(result["found"])
        self.assertIsNone(result["price"])
        self.assertIsNone(result["page"])
        self.assertEqual(result["match_score"], 0.0)
        self.assertIsNone(result["description_matched"])

    def test_unknown_section_raises(self):
        with self.assertRaises(ValueError):
            check_section_coverage("seccion_inexistente", self.engine.items)


if __name__ == "__main__":
    unittest.main(verbosity=2)

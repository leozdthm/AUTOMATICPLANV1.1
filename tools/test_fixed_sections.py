# -*- coding: utf-8 -*-
"""Valida las secciones fijas de AutomaticPlant sin abrir la UI.

Cubre que Clearing & Grubbing y Site Work:
- existan siempre al inicializar y al reiniciar secciones,
- vayan a Base Bid aunque haya BID Options,
- no se puedan eliminar,
- reciban las plantillas del PDF por id canonico.

Uso:
    .\\.venv\\Scripts\\python.exe tools\\test_fixed_sections.py
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.project_state import (  # noqa: E402
    FIXED_SECTION_IDS,
    FIXED_SECTION_LABELS,
    ProjectState,
)
from core.templates import TEMPLATES  # noqa: E402


class FakePDFEngine:
    def __init__(self):
        self.items = [{"description": "falso", "unit": "m2", "unit_cost": 1.0}]

    def is_loaded(self):
        return True

    def search_best(self, hint):
        return {
            "description": f"MATCH {hint}",
            "unit": "m2",
            "unit_cost": 1.0,
            "page": 1,
        }


class FixedSectionsTest(unittest.TestCase):
    def setUp(self):
        self.state = ProjectState()

    def test_default_state_has_only_fixed_sections(self):
        labels = [section["label"] for section in self.state.sections]
        self.assertEqual(labels, list(FIXED_SECTION_LABELS))
        self.assertEqual(
            [section["id"] for section in self.state.sections],
            list(FIXED_SECTION_IDS),
        )
        for section in self.state.sections:
            self.assertTrue(section["locked"])

    def test_reset_sections_always_includes_fixed(self):
        self.state.reset_sections(["PERSONAL"])
        ids = [section["id"] for section in self.state.sections]
        self.assertEqual(ids[:2], list(FIXED_SECTION_IDS))
        self.assertIn("PERSONAL", [s["label"] for s in self.state.sections])
        personal = self.state.sections[2]
        self.assertEqual(personal["bid"], "Base Bid")
        self.assertFalse(personal["locked"])
        self.assertEqual(personal["num"], "3.0")

    def test_fixed_sections_stay_in_base_bid_with_bid_options(self):
        self.state.reset_sections(
            ["PERSONAL", "EQUIPOS", "Site Work", "Clearing & Grubbing"],
            ["Option 1", "Option 2"],
        )
        by_label = {section["label"]: section for section in self.state.sections}
        self.assertEqual(by_label["Clearing & Grubbing"]["bid"], "Base Bid")
        self.assertEqual(by_label["Site Work"]["bid"], "Base Bid")
        self.assertEqual(by_label["PERSONAL"]["bid"], "Option 1")
        self.assertEqual(by_label["EQUIPOS"]["bid"], "Option 2")

    def test_reset_sections_deduplicates(self):
        self.state.reset_sections(
            ["PERSONAL", "PERSONAL", "Clearing & Grubbing", "Site Work"]
        )
        labels = [section["label"] for section in self.state.sections]
        self.assertEqual(labels.count("PERSONAL"), 1)
        self.assertEqual(labels.count("Clearing & Grubbing"), 1)
        self.assertEqual(labels.count("Site Work"), 1)

    def test_fixed_sections_cannot_be_removed(self):
        for section_id in FIXED_SECTION_IDS:
            self.assertFalse(self.state.remove_section(section_id))
            self.assertTrue(self.state.get_section(section_id))
            self.assertIn(section_id, self.state.items)

    def test_variable_section_can_be_removed(self):
        section_id = self.state.add_section("Base Bid", "PERSONAL")
        self.assertTrue(self.state.remove_section(section_id))
        self.assertFalse(self.state.get_section(section_id))
        self.assertNotIn(section_id, self.state.items)

    def test_legacy_state_gets_missing_fixed_sections(self):
        self.state.sections = [
            {"id": "custom_9", "bid": "Base Bid", "label": "PERSONAL", "num": "9.0"}
        ]
        self.state.items = {"custom_9": []}
        added = self.state.ensure_fixed_sections()
        self.assertEqual(added, 2)
        self.assertEqual(
            [s["id"] for s in self.state.sections[:2]],
            list(FIXED_SECTION_IDS),
        )

    def test_save_load_roundtrip_keeps_fixed_sections(self):
        self.state.reset_sections(["PERSONAL"])
        personal_id = next(
            s["id"] for s in self.state.sections if s["label"] == "PERSONAL"
        )
        self.state.add_item(personal_id, {"description": "Item", "unit": "u",
                                          "quantity": 1, "unit_cost": 10})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "proyecto.apjson")
            self.state.save(path)
            loaded = ProjectState()
            self.assertTrue(loaded.load(path))
        ids = [section["id"] for section in loaded.sections]
        self.assertEqual(ids[:2], list(FIXED_SECTION_IDS))
        self.assertIn(personal_id, ids)
        self.assertEqual(len(loaded.items[personal_id]), 1)

    def test_templates_only_load_into_fixed_sections(self):
        self.state.reset_sections(["PERSONAL"])
        added = self.state.load_templates_from_pdf(FakePDFEngine())
        expected = (
            len(TEMPLATES["bb_clearing"]) + len(TEMPLATES["bb_sitework"])
        )
        self.assertEqual(added, expected)
        self.assertEqual(len(self.state.items["bb_clearing"]), len(TEMPLATES["bb_clearing"]))
        self.assertEqual(len(self.state.items["bb_sitework"]), len(TEMPLATES["bb_sitework"]))
        personal_id = next(
            s["id"] for s in self.state.sections if s["label"] == "PERSONAL"
        )
        self.assertEqual(self.state.items[personal_id], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

import json
import os
from datetime import datetime
from core.templates import get_template, TEMPLATES


DEFAULT_SECTIONS = [
    {"id": "bb_clearing",  "bid": "Base Bid", "label": "Clearing & Grubbing", "num": "1.0", "locked": True},
    {"id": "bb_sitework",  "bid": "Base Bid", "label": "Site Work",            "num": "2.0", "locked": True},
]


class ProjectState:
    def __init__(self):
        self.project_name    = ""
        self.project_number  = ""
        self.location        = ""
        self.client          = ""
        self.date            = datetime.today().strftime("%Y-%m-%d")

        self.aiu_pct      = 0.15
        self.fin_pct      = 0.50
        self.loan_rate    = 0.015
        self.loan_months  = 4

        self.sections         = [s.copy() for s in DEFAULT_SECTIONS]
        self.items            = {s["id"]: [] for s in self.sections}
        self.pdf_path         = ""
        self.templates_loaded = False
        self._section_counter = 3

    # ------------------------------------------------------------------
    # Plantillas
    # ------------------------------------------------------------------

    def load_templates_from_pdf(self, pdf_engine):
        if not pdf_engine.is_loaded():
            return 0

        print(f"[ProjectState] Iniciando carga de plantillas. PDF tiene {len(pdf_engine.items)} items.")
        added = 0

        for section_id in ["bb_clearing", "bb_sitework"]:
            if section_id not in self.items:
                self.items[section_id] = []

            existing_descs = {
                it["description"] for it in self.items[section_id]
                if it.get("is_template")
            }

            for tpl in get_template(section_id):
                if tpl["description"] in existing_descs:
                    continue

                print(f"[ProjectState]   Buscando: {tpl['search_hint']}")
                match = pdf_engine.search_best(tpl["search_hint"])
                print(f"[ProjectState]   Resultado: {'encontrado' if match else 'sin match'}")

                if match:
                    new_item = {
                        "description": match["description"],
                        "unit":        match["unit"],
                        "unit_cost":   match["unit_cost"],
                        "quantity":    tpl.get("quantity", 0.0),
                        "category":    match.get("category", ""),
                        "page":        match.get("page", 0),
                        "is_template": True,
                    }
                else:
                    new_item = {
                        "description": tpl["description"],
                        "unit":        tpl["unit"],
                        "unit_cost":   0.0,
                        "quantity":    tpl.get("quantity", 0.0),
                        "category":    "Sin coincidencia en PDF",
                        "page":        0,
                        "is_template": True,
                    }

                self.add_item(section_id, new_item)
                added += 1

        self.templates_loaded = True
        print(f"[ProjectState] Carga de plantillas completa: {added} items agregados.")
        return added

    # ------------------------------------------------------------------
    # Secciones
    # ------------------------------------------------------------------

    def add_section(self, bid: str, label: str) -> str:
        num        = f"{self._section_counter}.0"
        section_id = f"custom_{self._section_counter}_{label[:8].lower().replace(' ', '_')}"
        self._section_counter += 1

        self.sections.append({
            "id":     section_id,
            "bid":    bid,
            "label":  label,
            "num":    num,
            "locked": False,
        })
        self.items[section_id] = []
        return section_id

    def remove_section(self, section_id: str) -> bool:
        section = self.get_section(section_id)
        if section.get("locked"):
            return False
        self.sections = [s for s in self.sections if s["id"] != section_id]
        self.items.pop(section_id, None)
        return True

    def get_section(self, section_id: str) -> dict:
        for s in self.sections:
            if s["id"] == section_id:
                return s
        return {}

    def get_sections_by_bid(self) -> dict:
        result = {}
        for s in self.sections:
            result.setdefault(s["bid"], []).append(s)
        return result

    # ------------------------------------------------------------------
    # Items
    # ------------------------------------------------------------------

    def add_item(self, section_id: str, item: dict) -> str:
        if section_id not in self.items:
            self.items[section_id] = []

        item_id = f"{section_id}_item_{len(self.items[section_id])}_{datetime.now().timestamp()}"
        item["item_id"] = item_id
        item.setdefault("quantity", 0)
        item.setdefault("is_template", False)
        self.items[section_id].append(item)
        return item_id

    def update_item(self, section_id: str, item_id: str, **kwargs):
        for item in self.items.get(section_id, []):
            if item["item_id"] == item_id:
                item.update(kwargs)
                return True
        return False

    def remove_item(self, section_id: str, item_id: str) -> bool:
        items  = self.items.get(section_id, [])
        target = next((i for i in items if i["item_id"] == item_id), None)
        if target and target.get("is_template"):
            return False
        self.items[section_id] = [i for i in items if i["item_id"] != item_id]
        return True

    def get_items(self, section_id: str) -> list:
        return self.items.get(section_id, [])

    def get_all_items_flat(self) -> list:
        flat = []
        for section_id, items in self.items.items():
            section = self.get_section(section_id)
            for item in items:
                flat.append({
                    **item,
                    "section_id":    section_id,
                    "section_label": section.get("label", ""),
                    "section_num":   section.get("num", "")
                })
        return flat

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------

    def save(self, filepath: str):
        data = {
            "project_name":       self.project_name,
            "project_number":     self.project_number,
            "location":           self.location,
            "client":             self.client,
            "date":               self.date,
            "aiu_pct":            self.aiu_pct,
            "fin_pct":            self.fin_pct,
            "loan_rate":          self.loan_rate,
            "loan_months":        self.loan_months,
            "sections":           self.sections,
            "items":              self.items,
            "pdf_path":           self.pdf_path,
            "templates_loaded":   self.templates_loaded,
            "_section_counter":   self._section_counter,
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, filepath: str) -> bool:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.project_name      = data.get("project_name", "")
            self.project_number    = data.get("project_number", "")
            self.location          = data.get("location", "")
            self.client            = data.get("client", "")
            self.date              = data.get("date", "")
            self.aiu_pct           = data.get("aiu_pct", 0.15)
            self.fin_pct           = data.get("fin_pct", 0.50)
            self.loan_rate         = data.get("loan_rate", 0.015)
            self.loan_months       = data.get("loan_months", 4)
            self.sections          = data.get("sections", [])
            self.items             = data.get("items", {})
            self.pdf_path          = data.get("pdf_path", "")
            self.templates_loaded  = data.get("templates_loaded", False)
            self._section_counter  = data.get("_section_counter", 3)
            return True
        except Exception as e:
            print(f"[ProjectState] Error al cargar: {e}")
            return False

    def is_empty(self) -> bool:
        return not self.project_name and all(
            len(v) == 0 for v in self.items.values()
        )
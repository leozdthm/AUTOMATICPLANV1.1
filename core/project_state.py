"""
core/project_state.py
Estado central del proyecto. Almacena secciones, ítems y parámetros.
"""

import json
import os
from datetime import datetime

from core.templates import get_template
from core.cost_library import CostLibrary


# Secciones fijas: requisito del cliente, presentes en toda licitacion.
FIXED_SECTIONS = [
    {"id": "bb_clearing", "bid": "Base Bid", "label": "Clearing & Grubbing", "num": "1.0", "locked": True},
    {"id": "bb_sitework", "bid": "Base Bid", "label": "Site Work",           "num": "2.0", "locked": True},
]
FIXED_SECTION_IDS = tuple(s["id"] for s in FIXED_SECTIONS)
FIXED_SECTION_LABELS = tuple(s["label"] for s in FIXED_SECTIONS)

# Secciones iniciales de una sesion vacia: solo las fijas. Las variables se
# eligen por proyecto en el dialogo "Nuevo Proyecto".
DEFAULT_SECTIONS = [s.copy() for s in FIXED_SECTIONS]


class ProjectState:
    def __init__(self):
        self.project_name = ""
        self.project_number = ""
        self.location = ""
        self.client = ""
        self.date = datetime.today().strftime("%Y-%m-%d")
        # Datos contractuales del resumen oficial (editables por proyecto).
        self.contract_number = "W9127826SA002"
        self.order_ref = "SBA27001"

        # Parámetros financieros
        self.aiu_pct = 0.15
        self.fin_pct = 0.50
        self.loan_rate = 0.015
        self.loan_months = 4

        # Secciones: lista de dicts con metadata
        self.sections = [s.copy() for s in DEFAULT_SECTIONS]

        # Ítems por sección: { section_id: [item_dicts] }
        self.items = {s["id"]: [] for s in self.sections}

        # Ruta del PDF cargado
        self.pdf_path = ""
        self.templates_loaded = False
        self._section_counter = len(self.sections) + 1
        self.cost_library = CostLibrary.from_files(
            os.path.join("data", "APUSPLANT.xlsx"),
            os.path.join("data", "BDPLANT.xlsx"),
        )

    def load_cost_library(self, apus_path=None, database_path=None):
        """Carga los catálogos Excel y retorna sus cantidades cargadas."""
        self.cost_library = CostLibrary.from_files(apus_path, database_path)
        return len(self.cost_library.apus_items), len(self.cost_library.database)

    def lookup_cost(self, description):
        """Busca un artículo en la base de datos de costos."""
        return self.cost_library.lookup(description)

    def load_apus_items(self):
        """Importa componentes APUS a las secciones estándar, sin duplicarlos."""
        group_to_section = {
            "SITEWORK": "bb_sitework",
            "BUILDING": "bb_vertical",
        }
        apus_sections = [
            section["id"] for section in self.sections
            if "APUS" in (section.get("label", "") or "").upper()
        ]
        added = 0
        for apus_item in self.cost_library.apus_items:
            section_id = (
                apus_sections[0] if apus_sections
                else group_to_section.get(apus_item.get("group", "").upper())
            )
            if not section_id or section_id not in self.items:
                continue
            existing = {
                item.get("apus_key")
                for item in self.items[section_id]
                if item.get("apus_key")
            }
            apus_key = f"{apus_item.get('activity', '')}|{apus_item.get('description', '')}"
            if apus_key in existing:
                continue
            catalog = self.lookup_cost(apus_item.get("description", ""))
            self.add_item(section_id, {
                "description": apus_item.get("description", ""),
                "unit": apus_item.get("unit", ""),
                "quantity": apus_item.get("quantity", 0.0),
                "unit_cost": catalog.get("unit_cost", 0.0) if catalog else apus_item.get("unit_cost", 0.0),
                "unit_cost_pdf": catalog.get("unit_cost", 0.0) if catalog else apus_item.get("unit_cost", 0.0),
                "is_template": True,
                "apus_key": apus_key,
                "apus_activity": apus_item.get("activity", ""),
            })
            added += 1
        return added

    def load_templates_from_pdf(self, pdf_engine):
        """Carga las plantillas base buscando coincidencias en el PDF usando PDFEngine.
        Retorna el número de items agregados."""
        if not pdf_engine.is_loaded():
            return 0

        added = 0
        for section_id in FIXED_SECTION_IDS:
            if section_id not in self.items:
                continue

            existing_descs = {it["description"] for it in self.items[section_id] if it.get("is_template")}

            for tpl in get_template(section_id):
                if tpl["description"] in existing_descs:
                    continue

                match = pdf_engine.search_best(tpl["search_hint"])
                if match:
                    new_item = {
                        "description": match["description"],
                        "unit": match.get("unit", tpl.get("unit", "")),
                        "quantity": tpl.get("quantity", 0.0),
                        "unit_cost_pdf": match.get("unit_cost", 0.0),
                        "unit_cost": match.get("unit_cost", 0.0),
                        "source_pdf_page": match.get("page", 0),
                        "calculated_totals": {},
                        "is_template": True,
                    }
                else:
                    new_item = {
                        "description": tpl["description"],
                        "unit": tpl.get("unit", ""),
                        "quantity": tpl.get("quantity", 0.0),
                        "unit_cost_pdf": 0.0,
                        "unit_cost": 0.0,
                        "source_pdf_page": 0,
                        "calculated_totals": {},
                        "is_template": True,
                    }

                self.add_item(section_id, new_item)
                added += 1

        return added

    # ------------------------------------------------------------------
    # Secciones
    # ------------------------------------------------------------------

    def reset_sections(self, selected_labels=None, bid_names=None) -> list:
        """Reinicia el proyecto con las 2 fijas mas las variables elegidas.

        Las secciones fijas siempre van a ``Base Bid`` y conservan sus ids y
        numeracion canonicos. Las variables se reparten round-robin entre los
        ``bid_names`` recibidos. Retorna las secciones creadas.
        """
        self.sections = [s.copy() for s in FIXED_SECTIONS]
        self.items = {s["id"]: [] for s in self.sections}
        self._section_counter = len(self.sections) + 1

        fixed_labels = {label.casefold() for label in FIXED_SECTION_LABELS}
        bids = [bid for bid in (bid_names or []) if bid]
        seen = set(fixed_labels)
        variable_index = 0

        for raw_label in selected_labels or []:
            label = (raw_label or "").strip()
            if not label or label.casefold() in seen:
                continue
            seen.add(label.casefold())
            bid = bids[variable_index % len(bids)] if bids else "Base Bid"
            self.add_section(bid=bid, label=label)
            variable_index += 1

        return list(self.sections)

    def ensure_fixed_sections(self) -> int:
        """Agrega las fijas faltantes en proyectos legados. Retorna cuantas agrego."""
        existing = {s.get("id") for s in self.sections}
        added = 0
        for index, fixed in enumerate(FIXED_SECTIONS):
            if fixed["id"] in existing:
                continue
            section = fixed.copy()
            section["bid"] = "Base Bid"
            self.sections.insert(min(index, len(self.sections)), section)
            self.items.setdefault(section["id"], [])
            existing.add(section["id"])
            added += 1
        return added

    def add_section(self, bid: str, label: str) -> str:
        """Agrega una sección personalizada. Retorna su id."""
        section_id = f"custom_{self._section_counter}_{label[:8].lower().replace(' ', '_')}"
        num = f"{self._section_counter}.0"
        self._section_counter += 1
        self.sections.append({
            "id": section_id,
            "bid": bid,
            "label": label,
            "num": num,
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
        """Agrupa secciones por bid option."""
        result = {}
        for s in self.sections:
            bid = s["bid"]
            if bid not in result:
                result[bid] = []
            result[bid].append(s)
        return result

    # ------------------------------------------------------------------
    # Ítems
    # ------------------------------------------------------------------

    def add_item(self, section_id: str, item: dict) -> str:
        """
        Agrega un ítem a una sección.
        """
        if section_id not in self.items:
            self.items[section_id] = []

        existing_ids = {it.get("item_id") for it in self.items[section_id] if it.get("item_id")}
        counter = len(self.items[section_id])
        item_id = f"{section_id}_item_{counter}"
        while item_id in existing_ids:
            counter += 1
            item_id = f"{section_id}_item_{counter}"
        
        # Construimos el diccionario estandarizado
        catalog_record = self.lookup_cost(item.get("description"))
        has_explicit_cost = "unit_cost" in item or "unit_cost_pdf" in item
        catalog_cost = catalog_record.get("unit_cost", 0.0) if catalog_record else 0.0
        new_item = {
            "item_id": item_id,
            "description": item.get("description", ""),
            "unit": item.get("unit", ""),
            "quantity": item.get("quantity", 0.0),
            "unit_cost_pdf": item.get("unit_cost_pdf", 0.0), 
            "unit_cost": item.get(
                "unit_cost", item.get("unit_cost_pdf", catalog_cost)
            ),
            "source_pdf_page": item.get("source_pdf_page", 0), 
            "calculated_totals": item.get("calculated_totals", {}), 
            "is_template": item.get("is_template", False),
            "apus_key": item.get("apus_key", ""),
            "apus_activity": item.get("apus_activity", ""),
        }

        if not has_explicit_cost and catalog_record:
            new_item["unit_cost_pdf"] = catalog_cost
            new_item["unit_cost"] = catalog_cost
            new_item["catalog_type"] = catalog_record.get("type", "")
            new_item["catalog_provider"] = catalog_record.get("provider", "")

        section = self.get_section(section_id)
        label_upper = (section.get("label", "") or "").upper()

        if "PERSONAL" in label_upper or "COSTOS PERSONAL" in label_upper:
            new_item.setdefault("cargo", new_item["description"])
            new_item.setdefault("salario_base", item.get("salario_base", 0.0))
            new_item.setdefault("horas_extra", item.get("horas_extra", 0.0))
            new_item.setdefault("viaticos", item.get("viaticos", 0.0))
            new_item.setdefault("prestaciones", item.get("prestaciones", 0.0))
            new_item.setdefault("prima_localizacion", item.get("prima_localizacion", 0.0))
            new_item.setdefault("subtotal", item.get("subtotal", 0.0))
            new_item.setdefault("meses_obra", item.get("meses_obra", ""))
            new_item.setdefault("valor_parcial", item.get("valor_parcial", 0.0))
            new_item.setdefault("factor_obra", item.get("factor_obra", item.get("factor", 1)))
            new_item.setdefault("dias_hombre", item.get("dias_hombre", ""))

        if "MAT" in label_upper and "CAMP" in label_upper:
            new_item.setdefault("clin", item.get("clin", ""))
            new_item.setdefault("peso", item.get("peso", ""))
            new_item.setdefault("factor", item.get("factor", 1))

        if "EQUIPOS" in label_upper:
            new_item.setdefault("cantidad", item.get("cantidad", item.get("quantity", 0.0)))
            new_item.setdefault("peso", item.get("peso", 0.0))
            new_item.setdefault("combustible", item.get("combustible", 0.0))
            new_item.setdefault("costo_combustible", item.get("costo_combustible", 0.0))
            new_item.setdefault("factor", item.get("factor", 1))
            new_item.setdefault("subtotal", item.get("subtotal", 0.0))

        if "TRANSPORTE" in label_upper:
            new_item.setdefault("peso_total", item.get("peso_total", 0.0))
            new_item.setdefault("porcentaje", item.get("porcentaje", 0.0))
            new_item.setdefault("peso_real", item.get("peso_real", 0.0))
            new_item.setdefault("costo_terrestre", item.get("costo_terrestre", 0.0))

        if "GASTOS DISEÑO" in label_upper or "GASTOS DISENO" in label_upper:
            new_item.setdefault("unit", item.get("unit", ""))
            new_item.setdefault("quantity", item.get("quantity", 0.0))
            new_item.setdefault("subtotal", item.get("subtotal", 0.0))

        if "ADMINISTRACION" in label_upper:
            new_item.setdefault("cantidades", item.get("cantidades", item.get("quantity", 0.0)))
            new_item.setdefault("valores", item.get("valores", 0.0))
            new_item.setdefault("total", item.get("total", 0.0))
            new_item.setdefault("factor", item.get("factor", 1))
            new_item.setdefault("vr_a_cargar", item.get("vr_a_cargar", 0.0))

        if "DBA" in label_upper:
            new_item.setdefault("category", item.get("category", ""))
            new_item.setdefault("qty", item.get("qty", item.get("quantity", 0.0)))
            new_item.setdefault("month_salary", item.get("month_salary", 0.0))
            new_item.setdefault("months_duration", item.get("months_duration", 0))
            new_item.setdefault("total_payroll", item.get("total_payroll", 0.0))

        if "MATERIAL OBRA CIVIL" in label_upper:
            new_item.setdefault("unit", item.get("unit", ""))
            new_item.setdefault("quantity", item.get("quantity", 0.0))
            new_item.setdefault("fase1", item.get("fase1", 0.0))
            new_item.setdefault("fase2", item.get("fase2", 0.0))
            new_item.setdefault("fase3", item.get("fase3", 0.0))
            new_item.setdefault("observaciones", item.get("observaciones", ""))
            new_item.setdefault("total", item.get("total", item.get("quantity", 0.0)))
            new_item.setdefault("precio_unit", item.get("precio_unit", item.get("unit_cost", 0.0)))
            new_item.setdefault("costo_mat", item.get("costo_mat", 0.0))
            new_item.setdefault("costo_transp", item.get("costo_transp", 0.0))
            new_item.setdefault("costo_total", item.get("costo_total", 0.0))
            new_item.setdefault("subtotal", item.get("subtotal", 0.0))

        if "MAQUINARIA" in label_upper:
            new_item.setdefault("unit", item.get("unit", ""))
            new_item.setdefault("quantity", item.get("quantity", 0.0))
            new_item.setdefault("equipo", item.get("equipo", new_item["description"]))
            new_item.setdefault("cant", item.get("cant", item.get("quantity", 0.0)))
            new_item.setdefault("horas", item.get("horas", 0.0))
            new_item.setdefault("costo_horas", item.get("costo_horas", 0.0))
            new_item.setdefault("transporte", item.get("transporte", 0.0))
            new_item.setdefault("total", item.get("total", item.get("subtotal", 0.0)))
            new_item.setdefault("subtotal", item.get("subtotal", 0.0))

        if item.get("sync_catalog") and (
            "APUS" in label_upper or "DBA" in label_upper
            or "BDA" in label_upper or "BASE DE DATOS" in label_upper
        ):
            duplicate = next(
                (
                    existing for existing in self.items[section_id]
                    if existing.get("description", "").casefold() == new_item["description"].casefold()
                    and existing.get("unit", "").casefold() == new_item["unit"].casefold()
                ),
                None,
            )
            if duplicate is not None:
                duplicate["quantity"] = duplicate.get("quantity", 0) + new_item.get("quantity", 0)
                return duplicate["item_id"]

        self.items[section_id].append(new_item)
        if item.get("sync_catalog"):
            self._sync_catalog_item(section_id, new_item)
        return item_id

    def _sync_catalog_item(self, source_section_id: str, source_item: dict):
        """Replica un ítem seleccionado en las hojas APUS y DBA del proyecto."""
        source_section = self.get_section(source_section_id)
        source_label = (source_section.get("label", "") or "").upper()
        if "APUS" in source_label or "DBA" in source_label or "BDA" in source_label or "BASE DE DATOS" in source_label:
            return

        link_key = f"{source_section_id}:{source_item['item_id']}"
        for section in self.sections:
            label = (section.get("label", "") or "").upper()
            if "APUS" not in label and "DBA" not in label and "BDA" not in label and "BASE DE DATOS" not in label:
                continue
            catalog_items = self.items.get(section["id"], [])
            if any(item.get("catalog_link_key") == link_key for item in catalog_items):
                continue
            duplicate = next(
                (
                    item for item in catalog_items
                    if item.get("description", "").casefold() == source_item.get("description", "").casefold()
                    and item.get("unit", "").casefold() == source_item.get("unit", "").casefold()
                ),
                None,
            )
            if duplicate is not None:
                duplicate["quantity"] = duplicate.get("quantity", 0) + source_item.get("quantity", 0)
                continue
            self.add_item(section["id"], {
                "description": source_item.get("description", ""),
                "unit": source_item.get("unit", ""),
                "quantity": source_item.get("quantity", 0.0),
                "unit_cost": source_item.get("unit_cost", 0.0),
                "unit_cost_pdf": source_item.get("unit_cost_pdf", 0.0),
                "catalog_type": source_item.get("catalog_type", ""),
                "catalog_provider": source_item.get("catalog_provider", ""),
                "catalog_link_key": link_key,
                "is_template": False,
            })

    def update_item(self, section_id: str, item_id: str, **kwargs):
        """Actualiza campos de un ítem, protegiendo los IDs."""
        # Campos que NO deberían cambiarse nunca vía update_item
        protected_fields = ["item_id", "source_pdf_page"]
        
        for item in self.items.get(section_id, []):
            if item["item_id"] == item_id:
                # Filtrar solo los campos permitidos
                updates = {k: v for k, v in kwargs.items() if k not in protected_fields}
                item.update(updates)
                
                # Opcional: Si el usuario cambió la cantidad, recalcular aquí mismo
                if "quantity" in kwargs:
                    # Aquí podrías volver a llamar a tu calculadora si quisieras 
                    # automatizar el recálculo en el estado
                    pass
                    
                return True
        return False



    def remove_item(self, section_id: str, item_id: str):
        items = self.items.get(section_id, [])
        self.items[section_id] = [i for i in items if i["item_id"] != item_id]

    def ensure_unique_item_ids(self) -> int:
        """Repara IDs de ítem duplicados o vacíos dentro de cada sección.

        Proyectos guardados con versiones anteriores pueden tener choques de
        `item_id` (el ID se generaba con `len(items)`). Un ID duplicado rompe
        el `Treeview` al abrir la sección. Retorna cuántos IDs se corrigieron.
        """
        fixed = 0
        for section_id, items in self.items.items():
            existing_ids = {it.get("item_id") for it in items if it.get("item_id")}
            used = set()
            for item in items:
                item_id = item.get("item_id")
                if not item_id or item_id in used:
                    counter = len(items)
                    new_id = f"{section_id}_item_{counter}"
                    while new_id in existing_ids or new_id in used:
                        counter += 1
                        new_id = f"{section_id}_item_{counter}"
                    item["item_id"] = new_id
                    existing_ids.add(new_id)
                    item_id = new_id
                    fixed += 1
                used.add(item_id)
        return fixed

    def get_items(self, section_id: str) -> list:
        return self.items.get(section_id, [])

    def get_all_items_flat(self) -> list:
        """Retorna todos los ítems de todas las secciones en lista plana."""
        flat = []
        for section_id, items in self.items.items():
            section = self.get_section(section_id)
            for item in items:
                flat.append({**item, "section_id": section_id,
                             "section_label": section.get("label", ""),
                             "section_num": section.get("num", "")})
        return flat

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------

    def save(self, filepath: str):
        data = {
            "project_name": self.project_name,
            "project_number": self.project_number,
            "location": self.location,
            "client": self.client,
            "date": self.date,
            "contract_number": self.contract_number,
            "order_ref": self.order_ref,
            "aiu_pct": self.aiu_pct,
            "fin_pct": self.fin_pct,
            "loan_rate": self.loan_rate,
            "loan_months": self.loan_months,
            "sections": self.sections,
            "items": self.items,
            "pdf_path": self.pdf_path,
            "templates_loaded": self.templates_loaded,
            "_section_counter": self._section_counter,
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, filepath: str) -> bool:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.project_name = data.get("project_name", "")
            self.project_number = data.get("project_number", "")
            self.location = data.get("location", "")
            self.client = data.get("client", "")
            self.date = data.get("date", "")
            self.contract_number = data.get("contract_number", "W9127826SA002")
            self.order_ref = data.get("order_ref", "SBA27001")
            self.aiu_pct = data.get("aiu_pct", 0.15)
            self.fin_pct = data.get("fin_pct", 0.50)
            self.loan_rate = data.get("loan_rate", 0.015)
            self.loan_months = data.get("loan_months", 4)
            self.sections = data.get("sections", [])
            self.items = data.get("items", {})
            self.pdf_path = data.get("pdf_path", "")
            self.templates_loaded = data.get("templates_loaded", False)
            self._section_counter = data.get("_section_counter", max(3, len(self.sections) + 1))
            added_fixed = self.ensure_fixed_sections()
            if added_fixed:
                print(f"[ProjectState] Agregadas {added_fixed} secciones fijas faltantes.")
            fixed = self.ensure_unique_item_ids()
            if fixed:
                print(f"[ProjectState] Reparados {fixed} item_id duplicados al cargar.")
            return True
        except Exception as e:
            print(f"[ProjectState] Error al cargar: {e}")
            return False

    def is_empty(self) -> bool:
        return not self.project_name and all(
            len(v) == 0 for v in self.items.values()
        )

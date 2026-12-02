"""
ui/views/section_view.py — tema claro
"""
import customtkinter as ctk
from tkinter import ttk, messagebox
import threading
import traceback


def _to_float(value, default=0.0):
    """Convierte a float de forma segura (acepta '1,5', ' 2 ', None, etc.)."""
    try:
        if isinstance(value, str):
            value = value.replace(",", ".").strip()
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


class SectionView(ctk.CTkFrame):
    def __init__(self, parent, section, state, calculator, pdf_engine, on_totals_change, on_delete_section=None):
        super().__init__(parent, corner_radius=0, fg_color="#F0F4F8")
        self.section = section
        self.state = state
        self.calculator = calculator
        self.pdf_engine = pdf_engine
        self.on_totals_change = on_totals_change
        self.on_delete_section = on_delete_section
        self.section_id = section.get("id", "")
        self._search_job = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        # Repara IDs duplicados heredados antes de poblar la tabla.
        try:
            self.state.ensure_unique_item_ids()
        except Exception:
            traceback.print_exc()
        self._build()
        try:
            self._refresh_table()
        except Exception as exc:
            traceback.print_exc()
            self._report_refresh_error(exc)

    def _build(self):
        # Encabezado
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 0))
        ctk.CTkLabel(header,
                     text=f"📂 {self.section.get('num','')}  {self.section.get('label','')}",
                     font=ctk.CTkFont(size=21, weight="bold"),
                     text_color="#0F172A", anchor="w").pack(anchor="w")
        ctk.CTkLabel(header, text=self.section.get("bid", ""),
                     font=ctk.CTkFont(size=14), text_color="#94A3B8",
                     anchor="w").pack(anchor="w", pady=(2, 0))

        # Panel de busqueda
        search_card = ctk.CTkFrame(self, corner_radius=16, fg_color="#FFFFFF",
                                    border_width=1, border_color="#DDE3EE")
        search_card.grid(row=1, column=0, sticky="ew", padx=24, pady=(14, 0))
        search_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(search_card, text="🔎 Agregar ítem desde Base de Datos",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#1E293B", anchor="w"
                     ).grid(row=0, column=0, padx=16, pady=(12, 6), sticky="w")

        if not self.pdf_engine.is_loaded():
            ctk.CTkLabel(
                search_card,
                text=("Sin PDF cargado: puedes agregar ítems manualmente y usar "
                      "los catálogos. La búsqueda en la base de costos se "
                      "habilita al cargar el PDF."),
                font=ctk.CTkFont(size=11), text_color="#B45309",
                anchor="w", justify="left", wraplength=760,
            ).grid(row=0, column=0, padx=16, pady=(30, 0), sticky="w")

        search_row = ctk.CTkFrame(search_card, fg_color="transparent")
        search_row.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        search_row.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self._on_search_change)
        ctk.CTkEntry(search_row, textvariable=self.search_var,
                     placeholder_text="🔍  Buscar por nombre (ej: excavacion, concreto...)",
                     height=42, font=ctk.CTkFont(size=14),
                     fg_color="#F8FAFC", border_color="#CBD5E1",
                     text_color="#1E293B"
                     ).grid(row=0, column=0, sticky="ew", padx=(4, 8))

        self.cat_var = ctk.StringVar(value="Todas las categorías")
        cats = ["Todas las categorías"] + self.pdf_engine.get_categories()
        ctk.CTkComboBox(search_row, values=cats, variable=self.cat_var,
                        width=200, command=self._on_category_filter,
                        fg_color="#F8FAFC", border_color="#CBD5E1",
                        text_color="#1E293B", button_color="#E2E8F0",
                        dropdown_fg_color="#FFFFFF"
                        ).grid(row=0, column=1, padx=4)

        self.results_frame = ctk.CTkFrame(search_card, fg_color="transparent")
        self.results_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))

        # Tabla
        table_area = ctk.CTkFrame(self, fg_color="transparent")
        table_area.grid(row=2, column=0, sticky="nsew", padx=24, pady=(14, 16))
        table_area.grid_columnconfigure(0, weight=1)
        table_area.grid_rowconfigure(1, weight=1)

        # Encabezado tabla + totales
        tbl_top = ctk.CTkFrame(table_area, fg_color="transparent")
        tbl_top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tbl_top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(tbl_top, text="Ítems de la sección",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#1E293B", anchor="w"
                     ).grid(row=0, column=0, sticky="w")

        self.lbl_cd = ctk.CTkLabel(tbl_top, text="CD: $0.00",
                                    font=ctk.CTkFont(size=13), text_color="#64748B")
        self.lbl_cd.grid(row=0, column=1, padx=12)

        self.lbl_total = ctk.CTkLabel(tbl_top, text="Total: $0.00",
                                       font=ctk.CTkFont(size=14, weight="bold"),
                                       text_color="#2563EB")
        self.lbl_total.grid(row=0, column=2, padx=4)

        # Treeview con tema claro
        tree_frame = ctk.CTkFrame(table_area, corner_radius=12, fg_color="#FFFFFF",
                                   border_width=1, border_color="#DDE3EE")
        tree_frame.grid(row=1, column=0, sticky="nsew")
        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("Light.Treeview",
                        background="#FFFFFF", foreground="#1E293B",
                        fieldbackground="#FFFFFF", rowheight=32,
                        font=("Arial", 12))
        style.configure("Light.Treeview.Heading",
                        background="#F8FAFC", foreground="#374151",
                        font=("Arial", 12, "bold"), relief="flat")
        style.map("Light.Treeview",
                  background=[("selected", "#DBEAFE")],
                  foreground=[("selected", "#1E40AF")])

        schema = self._get_section_schema()
        columns = self._get_columns_for_schema(schema)

        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                  style="Light.Treeview", selectmode="browse")

        col_config = self._get_col_config_for_schema(schema)
        for col_id, heading, width, anchor in col_config:
            self.tree.heading(col_id, text=heading)
            self.tree.column(col_id, width=width, anchor=anchor, minwidth=50)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        # Botones de accion
        action_bar = ctk.CTkFrame(table_area, fg_color="transparent")
        action_bar.grid(row=2, column=0, sticky="ew", pady=(8, 0))

        ctk.CTkButton(action_bar, text="✏ Editar cantidad", width=140, height=34,
                      fg_color="#EFF6FF", hover_color="#DBEAFE",
                      text_color="#2563EB", border_width=1, border_color="#BFDBFE",
                      corner_radius=10, command=self._edit_quantity).pack(side="left", padx=(0, 8))

        ctk.CTkButton(action_bar, text="🗑 Eliminar ítem", width=130, height=34,
                      fg_color="#FEF2F2", hover_color="#FEE2E2",
                      text_color="#DC2626", border_width=1, border_color="#FECACA",
                      corner_radius=10, command=self._delete_item).pack(side="left")

        ctk.CTkLabel(action_bar,
                     text="🔒 Los ítems de plantilla no se pueden eliminar.",
                     font=ctk.CTkFont(size=11), text_color="#94A3B8"
                     ).pack(side="left", padx=16)

    def _report_refresh_error(self, exc):
        """Muestra el fallo en la propia sección en vez de dejarla en blanco."""
        try:
            ctk.CTkLabel(
                self,
                text=f"⚠ No se pudieron mostrar todos los ítems de esta sección: {exc}",
                font=ctk.CTkFont(size=12), text_color="#DC2626", anchor="w",
                wraplength=900,
            ).grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 8))
        except Exception:
            traceback.print_exc()

    def _get_section_schema(self):
        label_upper = (self.section.get('label') or '').upper()
        if 'MAT' in label_upper and 'CAMP' in label_upper:
            return 'mat'
        if 'PERSONAL' in label_upper or 'COSTOS PERSONAL' in label_upper:
            return 'personal'
        if 'EQUIPOS' in label_upper:
            return 'equipos'
        if 'TRANSPORTE' in label_upper:
            return 'transporte'
        if 'GASTOS DISEÑO' in label_upper or 'GASTOS DISENO' in label_upper:
            return 'gastos_diseno'
        if 'ADMINISTRACION' in label_upper:
            return 'administracion'
        if 'DBA' in label_upper or 'BASE DE DATOS' in label_upper:
            return 'dba'
        if 'MATERIAL OBRA CIVIL' in label_upper:
            return 'material_obra_civil'
        if 'MAQUINARIA' in label_upper:
            return 'maquinaria'
        return 'default'

    def _get_columns_for_schema(self, schema):
        schema_map = {
            'mat': ("clin", "desc", "cant", "peso", "unit_price", "factor", "amount", "tpl"),
            'personal': ("cargo", "salario_base", "horas_extra", "viaticos", "prestaciones",
                         "prima_localizacion", "subtotal", "meses_obra", "valor_parcial",
                         "factor_obra", "dias_hombre", "tpl"),
            'equipos': ("desc", "cantidad", "unit_cost", "factor", "subtotal", "peso",
                        "combustible", "costo_combustible", "tpl"),
            'transporte': ("desc", "peso_total", "porcentaje", "peso_real", "costo_terrestre", "tpl"),
            'gastos_diseno': ("activ", "costdis", "costppto"),
            'administracion': ("desc", "cantidades", "valores", "total", "factor", "vr_a_cargar"),
            'dba': ("category", "desc", "qty", "month_salary", "months_duration", "total_payroll"),
            'material_obra_civil': ("desc", "fase1", "fase2", "fase3", "observaciones", 
                         "total", "precio_unit", "costo_mat", "costo_transp", "costo_total"),
            'maquinaria': ("equipo", "cant", "horas", "costo_horas", "transporte", "total"),
            'default': ("desc", "unit", "qty", "unit_cost", "c_directo", "aiu", "total", "tpl"),
        }
        return schema_map.get(schema, schema_map['default'])

    def _get_col_config_for_schema(self, schema):
        config_map = {
            'mat': [
                ("clin", "CLIN", 60, "center"),
                ("desc", "DESCRIPTION", 360, "w"),
                ("cant", "CANT", 80, "center"),
                ("peso", "PESO A TRANSP", 120, "center"),
                ("unit_price", "UNIT PRICE", 110, "e"),
                ("factor", "FACTOR", 80, "center"),
                ("amount", "AMOUNT", 110, "e"),
                ("tpl", "Tipo", 80, "center"),
            ],
            'personal': [
                ("cargo", "CARGO", 120, "w"),
                ("salario_base", "SALARIO BASE", 100, "e"),
                ("horas_extra", "HORAS EXTRA", 90, "e"),
                ("viaticos", "VIATICOS", 80, "e"),
                ("prestaciones", "PRESTACIONES", 90, "e"),
                ("prima_localizacion", "PRIMA LOCALIZACION", 120, "e"),
                ("subtotal", "SUBTOTAL", 100, "e"),
                ("meses_obra", "MESES OBRA", 80, "center"),
                ("valor_parcial", "VALOR PARCIAL", 100, "e"),
                ("factor_obra", "FACTOR OBRA", 80, "center"),
                ("dias_hombre", "DIAS HOMBRE", 80, "center"),
                ("tpl", "Tipo", 80, "center"),
            ],
            'equipos': [
                ("desc", "Descripción", 260, "w"),
                ("cantidad", "Cantidad", 80, "center"),
                ("unit_cost", "C. Unitario", 110, "e"),
                ("factor", "Factor", 80, "center"),
                ("subtotal", "Subtotal", 110, "e"),
                ("peso", "Peso", 90, "e"),
                ("combustible", "Combustible", 90, "e"),
                ("costo_combustible", "Costo Comb.", 110, "e"),
                ("tpl", "Tipo", 80, "center"),
            ],
            'transporte': [
                ("desc", "Descripción", 260, "w"),
                ("peso_total", "Peso total", 100, "e"),
                ("porcentaje", "%", 75, "center"),
                ("peso_real", "Peso real", 100, "e"),
                ("costo_terrestre", "Costo terrestre", 120, "e"),
                ("tpl", "Tipo", 80, "center"),
            ],
            'gastos_diseno': [
                ("activ", "ACTIVIDAD", 260, "w"),
                ("costdis", "COSTO DISEÑO", 70, "center"),
                ("costppto", "COSTO PPTO", 80, "center"),
            ],
            'administracion': [
                ("desc", "Descripción", 260, "w"),
                ("cantidades", "CANTIDADES", 100, "center"),
                ("valores", "VALORES", 100, "e"),
                ("total", "TOTAL", 100, "e"),
                ("factor", "FACTOR", 80, "center"),
                ("vr_a_cargar", "VR A CARGAR", 120, "e"),
            ],
            'dba': [
                ("category", "CATEGORY", 150, "w"),
                ("desc", "DESCRIPTION", 200, "w"),
                ("qty", "QTY", 70, "center"),
                ("month_salary", "MONTH SALARY U$", 130, "e"),
                ("months_duration", "MONTHS DURATION", 130, "center"),
                ("total_payroll", "TOTAL PAYROLL", 130, "e"),
            ],
             'material_obra_civil': [
                 ("desc",           "Material",          200, "w"),
                 ("fase1",          "Fase 1",             70, "center"),
                 ("fase2",          "Fase 2",             70, "center"),
                 ("fase3",          "Fase 3",             70, "center"),
                 ("observaciones",  "Observaciones",     160, "w"),
                 ("total",          "Total",              80, "e"),
                 ("precio_unit",    "Precio Unitario",   110, "e"),
                 ("costo_mat",      "Costo Material",    110, "e"),
                 ("costo_transp",   "Costo Transporte",  110, "e"),
                 ("costo_total",    "Costo Total",       110, "e"),

             ],
            'maquinaria': [
               ("equipo",       "Equipo",                    220, "w"),
               ("cant",         "Cant ($/hr)",                90, "e"),
               ("horas",        "Total Horas Est.",           110, "center"),
               ("costo_horas",  "Costo Total Horas",          120, "e"),
               ("transporte",   "Transporte",                 100, "e"),
               ("total",        "Total",                      100, "e"),
             ],
            'default': [
                ("desc", "Descripción", 300, "w"),
                ("unit", "Unidad", 65, "center"),
                ("qty", "Cantidad", 80, "center"),
                ("unit_cost", "C. Unitario", 95, "e"),
                ("c_directo", "C. Directo", 100, "e"),
                ("aiu", "AIU", 85, "e"),
                ("total", "Total", 100, "e"),
                ("tpl", "Tipo", 80, "center"),
            ],
        }
        return config_map.get(schema, config_map['default'])

    def _on_search_change(self, *args):
        if self._search_job:
            self.after_cancel(self._search_job)
        self._search_job = self.after(300, self._do_search)

    def _do_search(self):
        query = self.search_var.get().strip()
        cat = self.cat_var.get()
        for w in self.results_frame.winfo_children():
            w.destroy()
        if len(query) < 2:
            return

        def _search():
            results = self.pdf_engine.search(query, limit=6)
            if cat != "Todas las categorías":
                results = [r for r in results if r.get("category") == cat]
            catalog_results = []
            for record in self.state.cost_library.find(query):
                catalog_results.append({
                    "description": record["description"],
                    "unit": record.get("unit", ""),
                    "unit_cost": record.get("unit_cost", 0.0),
                    "category": "Base de Datos",
                    "source": "catalog",
                })
            apus_results = []
            for record in self.state.cost_library.apus_items:
                if query.casefold() not in str(record.get("description", "")).casefold():
                    continue
                catalog = self.state.lookup_cost(record.get("description", ""))
                apus_results.append({
                    "description": record.get("description", ""),
                    "unit": record.get("unit", ""),
                    "unit_cost": catalog.get("unit_cost", record.get("unit_cost", 0.0)) if catalog else record.get("unit_cost", 0.0),
                    "category": "APUS",
                    "source": "apus",
                })
            seen = {str(result.get("description", "")).casefold() for result in results}
            results.extend(result for result in catalog_results + apus_results
                if str(result["description"]).casefold() not in seen
            )
            results = results[:10]
            self.after(0, lambda: self._show_results(results))

        threading.Thread(target=_search, daemon=True).start()

    def _on_category_filter(self, val):
        self._do_search()

    def _show_results(self, results):
        for w in self.results_frame.winfo_children():
            w.destroy()
        if not results:
            ctk.CTkLabel(self.results_frame,
                         text="Sin resultados. Intenta con otro término.",
                         font=ctk.CTkFont(size=12), text_color="#94A3B8"
                         ).pack(anchor="w", padx=4, pady=4)
            return
        for item in results:
            row = ctk.CTkFrame(self.results_frame, corner_radius=6,
                               fg_color="#F8FAFC", border_width=1, border_color="#E2E8F0")
            row.pack(fill="x", pady=2)
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=item["description"], font=ctk.CTkFont(size=12),
                         text_color="#1E293B", anchor="w"
                         ).grid(row=0, column=0, padx=10, pady=8, sticky="w")
            ctk.CTkLabel(row, text=item.get("category",""), font=ctk.CTkFont(size=11),
                         text_color="#94A3B8", anchor="w"
                         ).grid(row=0, column=1, sticky="w")
            ctk.CTkLabel(row, text=f"${item['unit_cost']:,.2f} / {item['unit']}",
                         font=ctk.CTkFont(size=12, weight="bold"), text_color="#2563EB"
                         ).grid(row=0, column=2, padx=8)
            ctk.CTkButton(row, text="+ Agregar", width=90, height=28,
                          fg_color="#2563EB", hover_color="#1D4ED8", text_color="white",
                          command=lambda i=item: self._add_item(i)
                          ).grid(row=0, column=3, padx=8, pady=6)

    def _add_item(self, pdf_item):
        if self._get_section_schema() == 'dba':
            salary = pdf_item.get("unit_cost", 0.0)
            self.state.add_item(self.section_id, {
                "description": pdf_item["description"],
                "category": pdf_item.get("category", ""),
                "qty": 1.0,
                "month_salary": salary,
                "months_duration": 12,
                "total_payroll": salary * 12,
                "page": pdf_item.get("page", 0),
                "is_template": False,
            })
        else:
            self.state.add_item(self.section_id, {
                "description": pdf_item["description"], "unit": pdf_item["unit"],
                "unit_cost": pdf_item["unit_cost"], "quantity": 1.0,
                "category": pdf_item.get("category",""), "page": pdf_item.get("page",0),
                "sync_catalog": True,
                "is_template": False,
            })
        self._refresh_table()
        self.on_totals_change()
        self.search_var.set("")
        for w in self.results_frame.winfo_children():
            w.destroy()

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        items = self.state.get_items(self.section_id)
        total_cd = total_final = 0
        schema = self._get_section_schema()
        for item in items:
            unit_cost = _to_float(item.get("unit_cost", 0))
            quantity = _to_float(item.get("quantity", 0))
            calc = self.calculator.calc_item(
                unit_cost,
                quantity,
                final_override=item.get("final_override"),
                aiu_pct=item.get("aiu_pct"),
                fin_pct=item.get("fin_pct"),
                loan_rate=item.get("loan_rate"),
                loan_months=item.get("months"),
            )
            total_cd    += calc["c_directo"]
            total_final += calc["final"]
            tipo = "🔒 Plantilla" if item.get("is_template") else "Adicional"

            if schema == 'mat':
                clin = item.get('clin','')
                desc = item.get('description','')
                cant = item.get('quantity',0)
                peso = item.get('peso','')
                unit_price = item.get('unit_cost',0)
                factor = item.get('factor',1)
                amount = cant * unit_price * factor
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    clin, desc, f"{cant:,.2f}", peso,
                    f"${unit_price:,.2f}", f"{factor}", f"${amount:,.2f}", tipo,
                ))
            elif schema == 'personal':
                cargo = item.get('cargo','')
                salario_base = item.get('salario_base', 0)
                horas_extra = item.get('horas_extra', 0)
                viaticos = item.get('viaticos', 0)
                prestaciones = item.get('prestaciones', 0)
                prima_localizacion = item.get('prima_localizacion', 0)
                subtotal = item.get('subtotal', 0)
                meses_obra = item.get('meses_obra', '')
                valor_parcial = item.get('valor_parcial', 0)
                factor_obra = item.get('factor_obra', item.get('factor', 1))
                dias_hombre = item.get('dias_hombre', '')

                self.tree.insert("", "end", iid=item["item_id"], values=(
                    cargo, f"${salario_base:,.2f}", f"${horas_extra:,.2f}",
                    f"${viaticos:,.2f}", f"${prestaciones:,.2f}", f"${prima_localizacion:,.2f}",
                    f"${subtotal:,.2f}", meses_obra, f"${valor_parcial:,.2f}",
                    f"{factor_obra}", dias_hombre, tipo,
                ))
            elif schema == 'equipos':
                desc = item.get('description','')
                cantidad = item.get('cantidad', item.get('quantity',0))
                unit_cost = item.get('unit_cost', 0)
                factor = item.get('factor', 1)
                subtotal = cantidad * unit_cost * factor
                peso = item.get('peso', 0)
                combustible = item.get('combustible', 0)
                costo_combustible = item.get('costo_combustible', 0)
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    desc, f"{cantidad:,.2f}", f"${unit_cost:,.2f}", f"{factor}",
                    f"${subtotal:,.2f}", f"{peso}", f"{combustible}", f"${costo_combustible:,.2f}", tipo,
                ))
            elif schema == 'transporte':
                desc = item.get('description','')
                peso_total = item.get('peso_total', 0)
                porcentaje = item.get('porcentaje', 0)
                peso_real = item.get('peso_real', 0)
                costo_terrestre = item.get('costo_terrestre', 0)
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    desc, f"{peso_total}", f"{porcentaje}", f"{peso_real}",
                    f"${costo_terrestre:,.2f}", tipo,
                ))
            elif schema == 'gastos_diseno':
                desc = item.get('description','')
                costdis = item.get('costdis', 0)
                costppto = item.get('costppto', 0)
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    desc, f"${costdis:,.2f}", f"${costppto:,.2f}",
                ))
            elif schema == 'administracion':
                desc = item.get('description','')
                cantidades = item.get('cantidades', item.get('quantity', 0))
                valores = item.get('valores', 0)
                total = item.get('total', 0)
                factor = item.get('factor', 1)
                vr_a_cargar = item.get('vr_a_cargar', 0)
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    desc, f"{cantidades:,.2f}", f"${valores:,.2f}",
                    f"${total:,.2f}", f"{factor}", f"${vr_a_cargar:,.2f}",
                ))
            elif schema == 'dba':
                category = item.get('category', '')
                desc = item.get('description','')
                qty = item.get('qty', item.get('quantity', 0))
                month_salary = item.get('month_salary', 0)
                months_duration = item.get('months_duration', 0)
                total_payroll = item.get('total_payroll', 0)
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    category, desc, f"{qty:,.2f}", f"${month_salary:,.2f}",
                    f"{months_duration}", f"${total_payroll:,.2f}",
                ))
            elif schema == 'material_obra_civil':
                desc         = item.get('description', '')
                fase1        = item.get('fase1', 0)
                fase2        = item.get('fase2', 0)
                fase3        = item.get('fase3', 0)
                observ       = item.get('observaciones', '')
                total        = fase1 + fase2 + fase3
                precio_unit  = item.get('unit_cost', 0)
                costo_mat    = total * precio_unit
                costo_transp = item.get('costo_transp', 0)
                costo_total  = costo_mat + costo_transp
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    desc, f"{fase1:,.0f}", f"{fase2:,.0f}", f"{fase3:,.0f}",
                    observ, f"{total:,.0f}", f"${precio_unit:,.2f}",
                    f"${costo_mat:,.2f}", f"${costo_transp:,.2f}", f"${costo_total:,.2f}",
                ))
            elif schema == 'maquinaria':
                equipo      = item.get('description', '')
                cant        = item.get('unit_cost', 0)
                horas       = item.get('quantity', 0)
                costo_horas = cant * horas
                transporte  = item.get('transporte', 0)
                total       = costo_horas + transporte
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    equipo, f"${cant:,.2f}", f"{horas:,.0f}",
                    f"${costo_horas:,.2f}", f"${transporte:,.2f}", f"${total:,.2f}",
                ))
            else:
                self.tree.insert("", "end", iid=item["item_id"], values=(
                    item.get("description", ""), item.get("unit", ""),
                    f"{quantity:,.2f}", f"${unit_cost:,.2f}",
                    f"${calc['c_directo']:,.2f}", f"${calc['aiu_val']:,.2f}",
                    f"${calc['subtotal']:,.2f}", tipo,
                ))
        self.lbl_cd.configure(text=f"CD: ${total_cd:,.2f}")
        self.lbl_total.configure(text=f"Total: ${total_final:,.2f}")

    def _edit_quantity(self):
        selected = self.tree.selection()
        if not selected:
            return
        item_id = selected[0]
        item = next((i for i in self.state.get_items(self.section_id)
                     if i["item_id"] == item_id), None)
        if not item:
            return
        dialog = QuantityDialog(self, item)
        self.wait_window(dialog)
        if dialog.result is not None:
            field = "qty" if self._get_section_schema() == "dba" else "quantity"
            self.state.update_item(self.section_id, item_id, **{field: dialog.result})
            self._refresh_table()
            self.on_totals_change()

    def _delete_item(self):
        selected = self.tree.selection()
        if not selected:
            return
        item_id = selected[0]
        item = next((i for i in self.state.get_items(self.section_id)
                     if i["item_id"] == item_id), None)
        if item and item.get("is_template"):
            messagebox.showwarning("Ítem protegido",
                "Este ítem es de plantilla base y no se puede eliminar.\n"
                "Puedes editar su cantidad a 0 si no aplica.")
            return
        self.state.remove_item(self.section_id, item_id)
        self._refresh_table()
        self.on_totals_change()

    def refresh_totals(self):
        self._refresh_table()


class QuantityDialog(ctk.CTkToplevel):
    def __init__(self, parent, item):
        super().__init__(parent)
        self.title("Editar cantidad")
        self.geometry("340x180")
        self.resizable(False, False)
        self.configure(fg_color="#FFFFFF")
        self.grab_set()
        self.result = None
        desc = item["description"]
        ctk.CTkLabel(self, text=desc[:55] + ("..." if len(desc) > 55 else ""),
                     font=ctk.CTkFont(size=12), text_color="#64748B",
                     wraplength=300).pack(pady=(20, 6), padx=20)
        self.entry = ctk.CTkEntry(self, height=40, font=ctk.CTkFont(size=14),
                                   justify="center", fg_color="#F8FAFC",
                                   border_color="#CBD5E1", text_color="#1E293B")
        self.entry.insert(0, str(item.get("qty", item.get("quantity", 1))))
        self.entry.pack(fill="x", padx=40, pady=8)
        self.entry.select_range(0, "end")
        self.entry.focus()
        btn_f = ctk.CTkFrame(self, fg_color="transparent")
        btn_f.pack(pady=12)
        ctk.CTkButton(btn_f, text="Cancelar", width=100, fg_color="transparent",
                      border_width=1, border_color="#CBD5E1", text_color="#374151",
                      hover_color="#F1F5F9", command=self.destroy).pack(side="left", padx=6)
        ctk.CTkButton(btn_f, text="Guardar", width=100,
                      fg_color="#2563EB", hover_color="#1D4ED8", text_color="white",
                      command=self._save).pack(side="left", padx=6)
        self.bind("<Return>", lambda e: self._save())

    def _save(self):
        try:
            val = float(self.entry.get().replace(",", "."))
            if val >= 0:
                self.result = val
                self.destroy()
        except ValueError:
            pass

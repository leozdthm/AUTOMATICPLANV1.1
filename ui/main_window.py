"""
ui/main_window.py — con secciones dinamicas
"""
import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os

from core import PDFEngine, Calculator, ProjectState
from core.project_state import FIXED_SECTION_LABELS
from ui.theme import BG, SURFACE, BORDER, PRIMARY, PRIMARY_HOVER, TEXT
from core.excel_exporter import export_to_excel
from ui.views.section_view import SectionView
from ui.views.dashboard_view import DashboardView
from ui.widgets.sidebar import Sidebar
from ui.widgets.neon import NeonPulse
from ui.widgets.params_dialog import ParamsDialog
from ui.widgets.add_section_dialog import AddSectionDialog

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.pdf_engine = PDFEngine()
        self.project    = ProjectState()
        self.calculator = Calculator(
            aiu_pct=self.project.aiu_pct, fin_pct=self.project.fin_pct,
            loan_rate=self.project.loan_rate, loan_months=self.project.loan_months)

        self.title("AutomaticPlant — Presupuestador")
        self.geometry("1280x760")
        self.minsize(1000, 620)
        self.configure(fg_color=BG)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self, on_nav=self._navigate)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        self.content_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=BG)
        self.content_frame.grid(row=0, column=1, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(1, weight=1)

        self._build_topbar()
        self.current_view = None
        self._show_dashboard()
        self._build_footer()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_footer(self):
        footer = ctk.CTkFrame(self.content_frame, height=30, corner_radius=0,
                      fg_color=SURFACE, border_width=1, border_color=BORDER)
        footer.grid(row=2, column=0, sticky="ew")
        ctk.CTkLabel(footer, text="© 2026 Oscar Nova -Dev",
                     font=ctk.CTkFont(size=11), text_color=TEXT).pack(pady=4)

    def _build_topbar(self):
        topbar = ctk.CTkFrame(self.content_frame, height=54, corner_radius=0,
                      fg_color=SURFACE, border_width=1, border_color=BORDER)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_columnconfigure(1, weight=1)

        self.lbl_project = ctk.CTkLabel(topbar, text="Sin proyecto",
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color=TEXT, anchor="w")
        self.lbl_project.grid(row=0, column=0, padx=16, pady=14, sticky="w")
        try:
            # gentle neon pulse on the project label to draw attention
            # only color pulse for project label to avoid moving layout
            self._neon_project = NeonPulse(self.lbl_project, color_a="#06B6D4", color_b="#10B981", period_ms=2600, steps=80, pad_delta=0)
        except Exception:
            self._neon_project = None

        self.lbl_pdf_status = ctk.CTkLabel(topbar, text="⚠ Sin base de datos",
                            font=ctk.CTkFont(size=12), text_color=PRIMARY)
        self.lbl_pdf_status.grid(row=0, column=1, padx=8, sticky="w")

        btn_frame = ctk.CTkFrame(topbar, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=12, sticky="e")

        # keep references so we can wire hover animations (visual only)
        btn_pdf = ctk.CTkButton(btn_frame, text="Cargar PDF", width=110, height=32,
                  fg_color=PRIMARY, hover_color=PRIMARY_HOVER, text_color="white",
                  font=ctk.CTkFont(size=12), command=self._load_pdf
                  )
        btn_pdf.pack(side="left", padx=4)
        # force text color to remain white on hover
        btn_pdf._no_color_change = True

        btn_new = ctk.CTkButton(btn_frame, text="Nuevo proyecto", width=130, height=32,
                      fg_color="transparent", border_width=1, border_color="#CBD5E1",
                      text_color="#374151", hover_color="#F1F5F9",
                      font=ctk.CTkFont(size=12), command=self._new_project
                      )
        btn_new.pack(side="left", padx=4)

        btn_save = ctk.CTkButton(btn_frame, text="Guardar", width=90, height=32,
                      fg_color="transparent", border_width=1, border_color="#CBD5E1",
                      text_color="#374151", hover_color="#F1F5F9",
                      font=ctk.CTkFont(size=12), command=self._save_project
                      )
        btn_save.pack(side="left", padx=4)

        btn_open = ctk.CTkButton(btn_frame, text="Abrir proyecto", width=120, height=32,
                                 fg_color="transparent", border_width=1, border_color="#CBD5E1",
                                 text_color="#374151", hover_color="#F1F5F9",
                                 font=ctk.CTkFont(size=12), command=self._open_project
                                 )
        btn_open.pack(side="left", padx=4)
        try:
            self.sidebar._make_interactive(btn_open)
        except Exception:
            pass

        # Visual-only hover interactions: reuse Sidebar helper
        try:
            self.sidebar._make_interactive(btn_pdf)
            self.sidebar._make_interactive(btn_new)
            self.sidebar._make_interactive(btn_save)
        except Exception:
            pass

    def _navigate(self, target: str):
        if target == "dashboard":
            self._show_dashboard()
        elif target == "params":
            self._open_params()
        elif target == "export_excel":
            self._export_excel()
        elif target == "add_section":
            self._add_section()
        elif target.startswith("remove_section:"):
            self._remove_section(target.split(":", 1)[1])
        elif target.startswith("section:"):
            self._show_section(target.split(":", 1)[1])

    def _show_dashboard(self):
        self._clear_content()
        self.current_view = DashboardView(
            self.content_frame, state=self.project,
            calculator=self.calculator, on_open_section=self._show_section,
            on_add_section=self._add_section)
        self.current_view.grid(row=1, column=0, sticky="nsew")

    def _show_section(self, section_id: str):
        self._clear_content()
        section = self.project.get_section(section_id)
        if not section:
            messagebox.showerror("Sección no encontrada",
                "La sección seleccionada ya no existe en el proyecto.")
            self._show_dashboard()
            return
        try:
            view = SectionView(
                self.content_frame, section=section, state=self.project,
                calculator=self.calculator, pdf_engine=self.pdf_engine,
                on_totals_change=self._on_totals_change,
                on_delete_section=self._remove_section)
        except Exception as exc:
            messagebox.showerror(
                "No se pudo abrir la sección",
                f"No se pudo mostrar '{section.get('label', section_id)}'.\n\n{exc}")
            self._show_dashboard()
            return
        self.current_view = view
        self.current_view.grid(row=1, column=0, sticky="nsew")
        # Visual cue: highlight the selected section in the sidebar
        try:
            self.sidebar.highlight_section(section_id)
        except Exception:
            pass

    def _clear_content(self):
        if self.current_view:
            self.current_view.destroy()
            self.current_view = None

    def _add_section(self):
        existing_bids = list(self.project.get_sections_by_bid().keys())
        dialog = AddSectionDialog(self, existing_bids)
        self.wait_window(dialog)
        if dialog.result:
            self.project.add_section(
                bid=dialog.result["bid"],
                label=dialog.result["label"]
            )
            self.sidebar.update_sections(self.project.sections)
            self._show_dashboard()

    def _remove_section(self, section_id: str):
        section = self.project.get_section(section_id)
        if not section:
            return
        if section.get("locked"):
            messagebox.showwarning("Sección protegida",
                f"La sección '{section['label']}' es fija y no se puede eliminar.")
            return

        confirm = messagebox.askyesno(
            "Eliminar sección",
            f"¿Eliminar '{section['label']}'?\nSe perderán todos sus ítems.",
            icon="warning")
        if confirm:
            self.project.remove_section(section_id)
            self.sidebar.update_sections(self.project.sections)
            self._show_dashboard()

    def _open_params(self):
        dialog = ParamsDialog(self, self.project)
        self.wait_window(dialog)
        if dialog.result:
            self.project.aiu_pct     = dialog.result["aiu_pct"]
            self.project.fin_pct     = dialog.result["fin_pct"]
            self.project.loan_rate   = dialog.result["loan_rate"]
            self.project.loan_months = dialog.result["loan_months"]
            self.project.contract_number = dialog.result["contract_number"]
            self.project.order_ref = dialog.result["order_ref"]
            self.calculator.update_params(**dialog.result)
            self._show_dashboard()

    def _load_pdf(self):
        path = filedialog.askopenfilename(
            title="Seleccionar Base de Datos de Costos Directos",
            filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        self.project.pdf_path = path
        self.lbl_pdf_status.configure(text="⏳ Cargando PDF...", text_color="#6B7280")
        self.update()

        def _set_status(text, color="#6B7280"):
            self.after(0, lambda: self.lbl_pdf_status.configure(text=text, text_color=color))

        def _load():
            try:
                ok = self.pdf_engine.load_pdf(path,
                    progress_callback=lambda m, p: _set_status(f"⏳ {m}"))
                if ok and self.pdf_engine.is_loaded():
                    count = len(self.pdf_engine.items)
                    fname = os.path.basename(path)
                    _set_status("⏳ Cargando plantillas base...")
                    added = self.project.load_templates_from_pdf(self.pdf_engine)
                    _set_status(
                        f"✓ {fname}  ({count} ítems · {added} plantillas · APUS disponible)",
                        "#16A34A",
                    )
                    def _finish():
                        self.sidebar.update_categories(self.pdf_engine.get_categories())
                        self._show_dashboard()
                    self.after(0, _finish)
                else:
                    _set_status("✗ Error al leer el PDF", "#DC2626")
            except Exception as e:
                print(f"[_load_pdf] {e}")
                _set_status(f"✗ Error: {e}", "#DC2626")

        threading.Thread(target=_load, daemon=True).start()

    def _new_project(self):
        dialog = NewProjectDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            old_engine = self.pdf_engine
            # create fresh project and populate sections selected in the dialog
            self.project = ProjectState()

            self.project.project_name   = dialog.result["name"]
            self.project.project_number = dialog.result["number"]
            self.project.location       = dialog.result["location"]
            self.project.client         = dialog.result["client"]

            selected_sections = dialog.result.get("sections", [])
            has_bid = dialog.result.get("has_bid", False)
            bid_names = dialog.result.get("bid_names", []) or []
            self.project.reset_sections(
                selected_sections,
                bid_names if has_bid and bid_names else None,
            )
            self.lbl_project.configure(
                text=f"{dialog.result['number']} — {dialog.result['name']}")
            self.calculator = Calculator(
                aiu_pct=self.project.aiu_pct, fin_pct=self.project.fin_pct,
                loan_rate=self.project.loan_rate, loan_months=self.project.loan_months)
            if old_engine.is_loaded():
                self.project.load_templates_from_pdf(old_engine)
            self.sidebar.update_sections(self.project.sections)
            self._show_dashboard()

    def _save_project(self):
        if self.project.is_empty():
            messagebox.showinfo("Guardar", "No hay datos para guardar.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".apjson",
            filetypes=[("AutomaticPlant Project", "*.apjson")],
            title="Guardar proyecto")
        if path:
            self.project.save(path)
            messagebox.showinfo("Guardado", f"Proyecto guardado en:\n{path}")

    def _open_project(self):
        path = filedialog.askopenfilename(
            title="Abrir proyecto",
            filetypes=[("AutomaticPlant Project", "*.apjson")])
        if not path:
            return
        try:
            new_state=ProjectState()
            ok= new_state.load(path)
            if not ok:
                messagebox.showerror("Error al abrir", "No se pudo cargar el proyecto.")
                return
            self.project=new_state
            self.calculator = Calculator(
                aiu_pct=self.project.aiu_pct, 
                fin_pct=self.project.fin_pct,
                loan_rate=self.project.loan_rate, 
                loan_months=self.project.loan_months)
            self.lbl_project.configure(
                text=f"{self.project.project_number} — {self.project.project_name}")
            self.sidebar.update_sections(self.project.sections)
            self._show_dashboard()
            messagebox.showinfo("Proyecto abierto", 
                                f"Proyecto '{self.project.project_name}' cargado correctamente.")
        except Exception as e:
            messagebox.showerror("Error al abrir", f"No se pudo cargar el proyecto:\n{e}")
                 
            

    def _export_excel(self):
        if self.project.is_empty():
            messagebox.showinfo("Exportar", "No hay datos para exportar.")
            return
        if getattr(self, "_exporting", False):
            messagebox.showinfo("Exportar", "Ya se está generando un archivo Excel.")
            return
        nombre = self.project.project_number or "proyecto"
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=f"{nombre}_presupuesto.xlsx",
            title="Exportar a Excel")
        if not path:
            return

        # Exportar en segundo plano para no congelar la ventana.
        self._exporting = True
        previous_status = self.lbl_pdf_status.cget("text")
        previous_color = self.lbl_pdf_status.cget("text_color")
        self.lbl_pdf_status.configure(text="⏳ Exportando Excel...", text_color="#6B7280")
        section_ids = [section.get('id') for section in self.project.sections]
        project = self.project
        calculator = self.calculator

        def _finish(error):
            self._exporting = False
            try:
                self.lbl_pdf_status.configure(text=previous_status,
                                              text_color=previous_color)
            except Exception:
                pass
            if error is None:
                messagebox.showinfo("Excel generado", f"Archivo guardado en:\n{path}")
            else:
                messagebox.showerror("Error al exportar", str(error))

        def _worker():
            error = None
            try:
                export_to_excel(project, calculator, path, section_ids=section_ids)
            except Exception as exc:
                error = exc
            try:
                self.after(0, lambda: _finish(error))
            except Exception:
                # La ventana pudo cerrarse durante la exportación.
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def _on_totals_change(self):
        if hasattr(self.current_view, 'refresh_totals'):
            self.current_view.refresh_totals()

    def _on_close(self):
        self.destroy()


class NewProjectDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Nuevo Proyecto")
        # increase New Project dialog size so more options are visible
        # enlarge and allow resizing so footer remains reachable on different DPI
        self.geometry("1000x820")
        self.minsize(1000, 680)
        self.resizable(True, True)
        self.configure(fg_color="#FFFFFF")
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.result = None
        self._last_project_path = None
        self._load_last_project()
        self._build()
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 450
        y = (self.winfo_screenheight() // 2) - 380
        self.geometry(f"900x760+{x}+{y}")

    def _load_last_project(self):
        try:
            import json, os
            p = os.path.join("data", "last_project.json")
            self._last_project_path = p if os.path.exists(p) else None
        except Exception:
            self._last_project_path = None

    def _build(self):
        ctk.CTkLabel(self, text="Nuevo Proyecto",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color="#1E293B").pack(pady=(18, 6))
        ctk.CTkLabel(self, text="Completa las tres secciones para crear el proyecto",
                     font=ctk.CTkFont(size=12), text_color="#64748B").pack(pady=(0, 12))

        # Make the main dialog content scrollable so users can reach BID and buttons
        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=4)

        # --- Accordion: Datos básicos ---
        self.basic_frame = ctk.CTkFrame(container, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
        self._make_section_header(container, "Datos básicos", self.basic_frame, "Información principal del proyecto (obligatorio)")
        self.basic_frame.pack(fill="x", pady=(6, 10))

        self.entries = {}
        fields = [
            ("number", "Número de proyecto", "Ej: HAP 83012"),
            ("name", "Nombre del proyecto", "Ej: Hato Rincón School House"),
            ("location", "Ubicación", "Ej: Panamá"),
            ("client", "Cliente", "Ej: SEOBRA S.A.S"),
        ]
        for key, label, placeholder in fields:
            ctk.CTkLabel(self.basic_frame, text=label, anchor="w", font=ctk.CTkFont(size=12), text_color="#374151").pack(fill="x", pady=(8, 2), padx=12)
            entry = ctk.CTkEntry(self.basic_frame, placeholder_text=placeholder, height=36,
                                  fg_color="#FFFFFF", border_color="#CBD5E1", text_color="#1E293B")
            entry.pack(fill="x", padx=12)
            self.entries[key] = entry

        # prefill from last project if available
        if self._last_project_path:
            try:
                import json
                with open(self._last_project_path, 'r', encoding='utf-8') as f:
                    last = json.load(f)
                if last.get('number'):
                    self.entries['number'].insert(0, last.get('number'))
                if last.get('name'):
                    self.entries['name'].insert(0, last.get('name'))
                if last.get('location'):
                    self.entries['location'].insert(0, last.get('location'))
                if last.get('client'):
                    self.entries['client'].insert(0, last.get('client'))
            except Exception:
                pass

        # --- Accordion: Secciones ---
        self.sections_frame = ctk.CTkFrame(container, fg_color="#FEFEFF", corner_radius=8, border_width=1, border_color="#E2E8F0")
        self._make_section_header(container, "Secciones del proyecto", self.sections_frame, "Clearing & Grubbing y Site Work son fijas; marca las demás que apliquen")
        # do not expand this frame to fill all remaining space — keep room for BID + footer
        self.sections_frame.pack(fill="both", pady=(6, 10))

        # recommended sections (from user)
        recommended = [
            "Clearing & Grubbing","Site Work","Vehicle Maintenance Facility",
            "Facility Utilities","Electrical Service Conn","Design After Award",
            "Interior Packages","APUS","MAT CAMPAMENT","PERSONAL",
            "EQUIPOS","TRANSPORTE","GASTOS DISEÑO","ADMINISTRACION",
            "DBA","Base de Datos","MATERIAL OBRA CIVIL","MAQUINARIA"
        ]

        # scrollable area for section tiles
        scroll = ctk.CTkScrollableFrame(self.sections_frame, fg_color="transparent")
        # give the scrollable area an explicit, smaller height so it doesn't push BID/footer out
        try:
            scroll.configure(height=260)
        except Exception:
            pass
        scroll.pack(fill="both", expand=False, padx=12, pady=8)
        scroll.grid_columnconfigure(0, weight=1)
        self.section_vars = {}
        for name in recommended:
            is_fixed = name in FIXED_SECTION_LABELS
            var = ctk.BooleanVar(value=is_fixed)
            cb = ctk.CTkCheckBox(
                scroll,
                text=f"{name} (fija)" if is_fixed else name,
                variable=var, onvalue=True, offvalue=False,
                state="disabled" if is_fixed else "normal",
            )
            cb.pack(anchor="w", pady=6)
            self.section_vars[name] = var

        # --- Accordion: BID options ---
        self.bid_frame = ctk.CTkFrame(container, fg_color="#F8FAFC", corner_radius=8, border_width=1, border_color="#E2E8F0")
        self._make_section_header(container, "BID Options", self.bid_frame, "Configura si el proyecto tendrá BID Options y cuántos")
        self.bid_frame.pack(fill="x", pady=(6, 10))

        self.has_bid_var = ctk.BooleanVar(value=False)
        # when toggled, show inputs for naming each Bid Option
        ctk.CTkSwitch(self.bid_frame, text="¿Tiene BID Options?", variable=self.has_bid_var).pack(anchor="w", padx=12, pady=(12, 6))

        # number selector (0..10)
        options = [str(i) for i in range(0, 11)]
        self.bid_count = ctk.CTkOptionMenu(self.bid_frame, values=options, command=lambda v: self._refresh_bid_names())
        self.bid_count.set("0")
        self.bid_count.pack(anchor="w", padx=12, pady=(0, 12))

        # frame to hold bid name entries (visible only when has_bid_var is True)
        self.bid_names_frame = ctk.CTkFrame(self.bid_frame, fg_color="transparent")
        self.bid_names_frame.pack(fill="x", padx=12, pady=(0, 8))
        self.bid_name_entries = []
        # react to switch changes
        try:
            self.has_bid_var.trace_add("write", lambda *a: self._refresh_bid_names())
        except Exception:
            pass

        # Footer with actions — place inside the scrollable container so it can be reached
        ctk.CTkFrame(container, height=1, fg_color="#E2E8F0").pack(fill="x", pady=(8, 8))
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(12, 18))
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(btn_frame, text="Cancelar", height=46,
                      fg_color="#F8FAFC", border_width=1,
                      border_color="#CBD5E1", text_color="#374151",
                      hover_color="#E2E8F0", corner_radius=14,
                      command=self._cancel).grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkButton(btn_frame, text="Guardar", height=46,
                  fg_color="#2563EB", hover_color="#1D4ED8", text_color="white",
                  font=ctk.CTkFont(size=13, weight="bold"),
                  corner_radius=14,
                  command=self._confirm).grid(row=0, column=1, sticky="ew")

    def _make_section_header(self, parent, title, target_frame, subtitle=None):
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", pady=(8, 0))
        lbl = ctk.CTkLabel(hdr, text=title, font=ctk.CTkFont(size=13, weight="bold"), text_color="#0F172A")
        lbl.pack(side="left", padx=(4, 8))
        if subtitle:
            ctk.CTkLabel(hdr, text=subtitle, font=ctk.CTkFont(size=10), text_color="#475569").pack(side="left")

    def _refresh_bid_names(self):
        # rebuild the bid name entries according to the selected bid_count and switch
        try:
            # clear previous widgets
            for w in self.bid_names_frame.winfo_children():
                w.destroy()
        except Exception:
            pass

        if not getattr(self, 'has_bid_var', None) or not self.has_bid_var.get():
            self.bid_name_entries = []
            return

        try:
            count = int(self.bid_count.get()) if self.bid_count.get().isdigit() else 0
        except Exception:
            count = 0

        self.bid_name_entries = []
        for i in range(count):
            label = ctk.CTkLabel(self.bid_names_frame, text=f"Nombre Opción {i+1}", anchor="w", font=ctk.CTkFont(size=11))
            label.pack(fill="x", pady=(6, 2))
            entry = ctk.CTkEntry(self.bid_names_frame, placeholder_text=f"Opción {i+1}", height=30)
            entry.insert(0, f"Option {i+1}")
            entry.pack(fill="x", pady=(0, 4))
            self.bid_name_entries.append(entry)

    def _cancel(self):
        self.result = None
        self.destroy()

    def _confirm(self):
        # validate mandatory fields
        number = self.entries['number'].get().strip()
        name = self.entries['name'].get().strip()
        if not number or not name:
            messagebox.showwarning("Datos requeridos", "El número y nombre del proyecto son obligatorios.", parent=self)
            return

        location = self.entries['location'].get().strip()
        client = self.entries['client'].get().strip()
        selected_sections = [
            name for name, var in self.section_vars.items()
            if name in FIXED_SECTION_LABELS or var.get()
        ]
        has_bid = bool(self.has_bid_var.get())
        bid_count = int(self.bid_count.get()) if self.bid_count.get().isdigit() else 0
        # collect bid option names (if any)
        bid_names = []
        if has_bid and bid_count > 0:
            for e in getattr(self, 'bid_name_entries', []):
                name = e.get().strip()
                if not name:
                    name = f"Option {len(bid_names)+1}"
                bid_names.append(name)

        payload = {
            "number": number,
            "name": name,
            "location": location,
            "client": client,
            "sections": selected_sections,
            "has_bid": has_bid,
            "bid_count": bid_count,
            "bid_names": bid_names,
        }

        # persist last project for autocomplete convenience
        try:
            import json, os
            os.makedirs("data", exist_ok=True)
            with open(os.path.join("data", "last_project.json"), "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

        self.result = payload
        self.destroy()



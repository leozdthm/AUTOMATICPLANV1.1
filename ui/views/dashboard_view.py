"""
ui/views/dashboard_view.py — con secciones dinámicas
"""
import customtkinter as ctk
import ui.theme as theme


class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, state, calculator, on_open_section, on_add_section):
        super().__init__(parent, corner_radius=0, fg_color=theme.BG)
        self.state = state
        self.calculator = calculator
        self.on_open_section = on_open_section
        self.on_add_section = on_add_section
        self.grid_columnconfigure(0, weight=1)
        self._anim_handles = []
        self._build()

    def _build(self):
        ctk.CTkLabel(self, text="Dashboard del Proyecto",
                 font=theme.fonts['TITLE'],
                 text_color=theme.TEXT, anchor="w"
                 ).pack(fill="x", padx=24, pady=(20, 0))

        # Info del proyecto
        info_card = ctk.CTkFrame(self, corner_radius=10, fg_color="#FFFFFF",
                                  border_width=1, border_color=theme.BORDER)
        info_card.pack(fill="x", padx=24, pady=(12, 0))
        grid = ctk.CTkFrame(info_card, fg_color="transparent")
        grid.pack(fill="x", padx=20, pady=16)
        grid.grid_columnconfigure((0, 1, 2, 3), weight=1)

        for col, (label, val) in enumerate([
            ("Proyecto",  self.state.project_number or "—"),
            ("Nombre",    self.state.project_name or "Sin nombre"),
            ("Ubicación", self.state.location or "—"),
            ("Cliente",   self.state.client or "—"),
        ]):
            f = ctk.CTkFrame(grid, fg_color="transparent")
            f.grid(row=0, column=col, sticky="ew", padx=8)
            ctk.CTkLabel(f, text=label, font=theme.fonts['NORMAL'],
                         text_color=theme.SECONDARY_TEXT, anchor="w").pack(anchor="w")
            ctk.CTkLabel(f, text=val, font=ctk.CTkFont(size=14, weight="bold"),
                         text_color=theme.TEXT, anchor="w").pack(anchor="w")

        # Parámetros
        params_card = ctk.CTkFrame(self, corner_radius=8, fg_color="#EFF6FF",
                                    border_width=1, border_color=theme.BORDER)
        params_card.pack(fill="x", padx=24, pady=(10, 0))
        ctk.CTkLabel(params_card,
            text=f"AIU: {self.state.aiu_pct*100:.1f}%   •   "
                 f"Financiado: {self.state.fin_pct*100:.0f}%   •   "
                 f"Tasa: {self.state.loan_rate*100:.2f}%/mes   •   "
                 f"Meses: {self.state.loan_months}",
            font=theme.fonts['NORMAL'], text_color=theme.ACCENT
        ).pack(padx=16, pady=8, anchor="w")

        # Tarjetas totales
        ctk.CTkLabel(self, text="Resumen financiero",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#1E293B", anchor="w"
                     ).pack(fill="x", padx=24, pady=(16, 6))

        totals_frame = ctk.CTkFrame(self, fg_color="transparent")
        totals_frame.pack(fill="x", padx=24)
        totals_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        all_items = []
        for s in self.state.sections:
            all_items.extend(self.state.get_items(s["id"]))
        st = self.calculator.calc_section_totals(all_items)

        cards = [
            ("Costo Directo", f"${st['total_cd']:,.2f}",    "#DBEAFE", "#1D4ED8", "#1E40AF"),
            ("AIU",           f"${st['total_aiu']:,.2f}",   "#F3F4F6", "#374151", "#111827"),
            ("Financiación",  f"${st['total_fin']:,.2f}",   "#F3F4F6", "#374151", "#111827"),
            ("TOTAL",         f"${st['total_final']:,.2f}", "#DCFCE7", "#16A34A", "#14532D"),
        ]
        self.total_labels = {}
        for col, (label, value, bg, lc, vc) in enumerate(cards):
            card = ctk.CTkFrame(totals_frame, corner_radius=theme.CARD_RADIUS, fg_color=bg,
                                border_width=1, border_color=theme.BORDER)
            card.grid(row=0, column=col, sticky="ew", padx=6, pady=4)
            ctk.CTkLabel(card, text=label, font=theme.fonts['SMALL'],
                         text_color=lc).pack(pady=(14, 2))
            val_lbl = ctk.CTkLabel(card, text=value, font=ctk.CTkFont(size=18, weight="bold"),
                         text_color=vc)
            val_lbl.pack(pady=(0, 14))
            # store reference for animation
            key = label.lower().replace(' ', '_')
            self.total_labels[key] = val_lbl

        # animate totals in
        try:
            self._animate_totals({
                'costo_directo': st['total_cd'],
                'aiu': st['total_aiu'],
                'financiación': st['total_fin'],
                'total': st['total_final']
            })
        except Exception:
            # fallback: set texts directly
            for k, lbl in self.total_labels.items():
                pass

        # Encabezado secciones + botón agregar
        sec_header = ctk.CTkFrame(self, fg_color="transparent")
        sec_header.pack(fill="x", padx=24, pady=(16, 6))
        ctk.CTkLabel(sec_header, text="Secciones del proyecto",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#1E293B").pack(side="left")
        ctk.CTkButton(sec_header, text="＋ Nueva sección", width=140, height=30,
                      fg_color="#EFF6FF", hover_color="#DBEAFE",
                      text_color="#2563EB", border_width=1, border_color="#BFDBFE",
                      font=ctk.CTkFont(size=12),
                      command=self.on_add_section).pack(side="right")

        # Lista de secciones
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 16))
        scroll.grid_columnconfigure(0, weight=1)

        for section in self.state.sections:
            items = self.state.get_items(section["id"])
            st = self.calculator.calc_section_totals(items)
            n = len(items)
            n_tpl = len([i for i in items if i.get("is_template")])
            is_locked = section.get("locked", False)

            row = ctk.CTkFrame(scroll, corner_radius=8, fg_color="#FFFFFF",
                               border_width=1, border_color="#E2E8F0")
            row.pack(fill="x", pady=4)
            row.grid_columnconfigure(1, weight=1)

            # Badge locked o custom
            badge_color = "#E0F2FE" if is_locked else "#F0FDF4"
            badge_text  = "🔒 Fija" if is_locked else "✏ Custom"
            badge_tc    = "#0369A1" if is_locked else "#15803D"

            ctk.CTkLabel(row, text=section.get("num", ""),
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color="#94A3B8", width=50, anchor="center"
                         ).grid(row=0, column=0, padx=12, pady=12)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.grid(row=0, column=1, sticky="ew", padx=4)

            name_row = ctk.CTkFrame(info, fg_color="transparent")
            name_row.pack(anchor="w", fill="x")
            ctk.CTkLabel(name_row, text=section.get("label", ""),
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color="#1E293B").pack(side="left")
            ctk.CTkLabel(name_row, text=f"  {badge_text}",
                         font=ctk.CTkFont(size=10),
                         text_color=badge_tc).pack(side="left", pady=(2, 0))

            sub = f"{section.get('bid','')}  •  {n} ítems"
            if n_tpl:
                sub += f"  ({n_tpl} plantilla)"
            ctk.CTkLabel(info, text=sub, font=ctk.CTkFont(size=12),
                         text_color="#94A3B8", anchor="w").pack(anchor="w")

            sec_lbl = ctk.CTkLabel(row, text=f"${st['total_final']:,.2f}",
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color="#2563EB"
                         )
            sec_lbl.grid(row=0, column=2, padx=12)

            # hover effect for row
            def _on_enter(e, r=row):
                try:
                    r.configure(border_color="#CBD5E1")
                except:
                    pass

            def _on_leave(e, r=row):
                try:
                    r.configure(border_color="#E2E8F0")
                except:
                    pass

            row.bind("<Enter>", _on_enter)
            row.bind("<Leave>", _on_leave)

            # animate section total
            self._animate_label_number(sec_lbl, 0, st['total_final'])

            btn_frame = ctk.CTkFrame(row, fg_color="transparent")
            btn_frame.grid(row=0, column=3, padx=12, pady=12)

            ctk.CTkButton(btn_frame, text="Abrir →", width=80, height=30,
                          fg_color="#EFF6FF", hover_color="#DBEAFE",
                          text_color="#2563EB", border_width=1, border_color="#BFDBFE",
                          command=lambda sid=section["id"]: self.on_open_section(sid)
                          ).pack(side="left", padx=(0, 4))

            if not is_locked:
                ctk.CTkButton(btn_frame, text="🗑", width=30, height=30,
                              fg_color="#FEF2F2", hover_color="#FEE2E2",
                              text_color="#DC2626", border_width=1, border_color="#FECACA",
                              command=lambda sid=section["id"]: self._confirm_delete(sid)
                              ).pack(side="left")

    def _confirm_delete(self, section_id):
        from tkinter import messagebox
        section = self.state.get_section(section_id)
        confirm = messagebox.askyesno(
            "Eliminar sección",
            f"¿Eliminar '{section['label']}'?\nSe perderán todos sus ítems.",
            icon="warning")
        if confirm:
            self.state.remove_section(section_id)
            # Reconstruir el dashboard
            for widget in self.winfo_children():
                widget.destroy()
            self._build()

    # --- Animation helpers ------------------------------------------------
    def _animate_label_number(self, label, start, end, duration=600):
        # animate numeric label from start to end
        steps = max(6, int(duration / 40))
        delta = (end - start) / steps if steps else 0
        current = start

        def step(i=0, val=current):
            nonlocal current
            if i >= steps:
                label.configure(text=f"${end:,.2f}")
                return
            current += delta
            label.configure(text=f"${current:,.2f}")
            label.after(40, lambda: step(i+1))

        step()

    def _animate_totals(self, values: dict):
        # mapping keys to label keys used above
        mapping = {
            'costo_directo': 'costo_directo',
            'aiu': 'aiu',
            'financiación': 'financiación',
            'total': 'total'
        }
        for k, v in values.items():
            key = k.lower().replace(' ', '_')
            lbl = self.total_labels.get(key)
            if lbl:
                self._animate_label_number(lbl, 0, v)

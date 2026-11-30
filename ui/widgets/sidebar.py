"""
ui/widgets/sidebar.py — con botones agregar/eliminar secciones
"""
import customtkinter as ctk
import ui.theme as theme
from ui.widgets.neon import NeonPulse


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_nav):
        # aumentar ancho del sidebar ligeramente para mejorar legibilidad
        super().__init__(parent, width=280, corner_radius=0,
                 fg_color=theme.SURFACE, border_width=1, border_color=theme.BORDER)
        self.on_nav = on_nav
        # mapping section_id -> button widget for highlighting
        self._section_buttons = {}
        self._selected_section = None
        self.grid_propagate(False)
        self._build()

    def _build(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent", height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        self.header_label = ctk.CTkLabel(header, text="⚙ AutomaticPlant",
             font=theme.fonts['H1'],
             text_color=theme.TEXT, anchor="w")
        self.header_label.pack(side="left", padx=18, pady=18)
        try:
            # subtle neon pulse on the sidebar title
            # only color pulse; avoid moving layout by setting pad_delta=0
            self._neon_header = NeonPulse(self.header_label, color_a="#7C3AED", color_b="#06B6D4", period_ms=2200, steps=60, pad_delta=0)
        except Exception:
            self._neon_header = None

        self._sep()
        # Títulos principales del sidebar: usar fuente destacada
        self._label("MENÚ", kind='title')
        self._btn("🏠  Dashboard",   "dashboard")
        self._btn("⚙  Parámetros",  "params")

        self._sep()

        # Encabezado de secciones + botón agregar
        sec_header = ctk.CTkFrame(self, fg_color="transparent")
        sec_header.pack(fill="x", padx=8, pady=(6, 2))
        ctk.CTkLabel(sec_header, text="SECCIONES",
             font=theme.fonts['H2'],
             text_color=theme.SECONDARY_TEXT).pack(side="left", padx=8)
        add_btn = ctk.CTkButton(sec_header, text="＋", width=34, height=26,
            fg_color=theme.MUTED_BG, hover_color="#DBEAFE",
            text_color=theme.PRIMARY, border_width=1, border_color="#BFDBFE",
            font=theme.fonts['NORMAL'],
            command=lambda: self.on_nav("add_section")
            )
        add_btn.pack(side="right", padx=6)
        self._make_interactive(add_btn)

        self.sections_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=theme.BORDER,
            scrollbar_button_hover_color=theme.PRIMARY)
        self.sections_frame.pack(fill="both", expand=True, padx=2)

        # Secciones por defecto
        self.update_sections([
            {"id": "bb_clearing", "bid": "Base Bid", "label": "Clearing & Grubbing", "num": "1.0", "locked": True},
            {"id": "bb_sitework", "bid": "Base Bid", "label": "Site Work",            "num": "2.0", "locked": True},
        ])

        self._sep()
        self._label("EXPORTAR", kind='title')
        self._btn("📄  Bidding Schedule", "bidding_schedule")
        self._btn("📊  Breakdown",        "breakdown")
        self._btn("💾  Exportar Excel",   "export_excel")

    def _sep(self):
        ctk.CTkFrame(self, height=1, fg_color=theme.BORDER).pack(fill="x", pady=4)

    def _label(self, text, kind='normal'):
        """Render a sidebar section label. kind='title' uses a larger, decorative font."""
        f = theme.fonts['H2'] if kind == 'title' else theme.fonts['NORMAL']
        pad_y = (10, 6) if kind == 'title' else (8, 4)
        ctk.CTkLabel(self, text=text, font=f,
                 text_color=theme.SECONDARY_TEXT, anchor="w").pack(fill="x", padx=16, pady=pad_y)

    def _btn(self, text, target):
        # botones principales: fuente más legible y ligeramente más grande
        btn = ctk.CTkButton(self, text=text, anchor="w", height=42, corner_radius=8,
                  fg_color="transparent", hover_color=theme.MUTED_BG,
                  text_color=theme.TEXT, font=theme.fonts['H2'],
                  command=lambda t=target: self.on_nav(t))
        btn.pack(fill="x", padx=10, pady=6)
        self._make_interactive(btn)
        return btn

    # --- Interactive hover helpers ---------------------------------
    def _make_interactive(self, widget):
        """Add enter/leave hover animation to a widget: pad shift + color change."""
        # store originals
        try:
            mgr = widget.winfo_manager()
        except Exception:
            mgr = None
        # original padding
        orig_pad = 10
        try:
            if mgr == 'pack':
                info = widget.pack_info()
                orig_pad = info.get('padx', 10)
            elif mgr == 'grid':
                info = widget.grid_info()
                orig_pad = info.get('padx', 0) or 0
        except Exception:
            orig_pad = 10

        widget._orig_pad = orig_pad
        widget._orig_text_color = widget.cget('text_color') if 'text_color' in widget.keys() else theme.TEXT
        widget._anim_after = None

        def on_enter(e, w=widget):
            # color change
            try:
                if not getattr(w, '_no_color_change', False):
                    w.configure(text_color=theme.PRIMARY)
            except Exception:
                pass
            # animate pad out
            self._animate_pad(w, w._orig_pad, w._orig_pad + 8)

        def on_leave(e, w=widget):
            try:
                if not getattr(w, '_no_color_change', False):
                    w.configure(text_color=w._orig_text_color)
            except Exception:
                pass
            # animate pad back
            self._animate_pad(w, getattr(w, '_current_pad', w._orig_pad), w._orig_pad)

        widget.bind('<Enter>', on_enter)
        widget.bind('<Leave>', on_leave)

    def _animate_pad(self, widget, start, end, steps=6, delay=20):
        # Cancel existing animation
        if getattr(widget, '_anim_after', None):
            try:
                widget.after_cancel(widget._anim_after)
            except Exception:
                pass
            widget._anim_after = None

        delta = (end - start) / max(1, steps)
        step = 0

        def _step():
            nonlocal step
            step += 1
            cur = start + delta * step
            # apply padding depending on manager
            try:
                mgr = widget.winfo_manager()
                if mgr == 'pack':
                    widget.pack_configure(padx=int(cur))
                elif mgr == 'grid':
                    widget.grid_configure(padx=int(cur))
                widget._current_pad = int(cur)
            except Exception:
                pass
            if step < steps:
                widget._anim_after = widget.after(delay, _step)
            else:
                widget._anim_after = None

        _step()

    def highlight_section(self, section_id: str):
        """Visually mark a section as selected (pop-out animation + color)."""
        for sid, btn in list(self._section_buttons.items()):
            try:
                if sid == section_id:
                    btn.configure(fg_color=theme.MUTED_BG, text_color=theme.PRIMARY)
                    # ensure interactive props exist
                    if not hasattr(btn, '_orig_pad'):
                        btn._orig_pad = 8
                    self._animate_pad(btn, getattr(btn, '_current_pad', btn._orig_pad), btn._orig_pad + 10)
                else:
                    btn.configure(fg_color="transparent", text_color=theme.TEXT)
                    self._animate_pad(btn, getattr(btn, '_current_pad', getattr(btn, '_orig_pad', 8)), getattr(btn, '_orig_pad', 8))
            except Exception:
                pass
        self._selected_section = section_id

    def update_sections(self, sections: list):
        """Reconstruye la lista de secciones en el sidebar."""
        for w in self.sections_frame.winfo_children():
            w.destroy()

        # Agrupar por bid
        groups = {}
        for s in sections:
            groups.setdefault(s.get("bid", "Otros"), []).append(s)

        for bid_name, items in groups.items():
            ctk.CTkLabel(self.sections_frame, text=f"  {bid_name}",
                         font=theme.fonts['H2'], text_color=theme.SECONDARY_TEXT,
                         anchor="w").pack(fill="x", padx=8, pady=(8, 2))

            for section in items:
                row = ctk.CTkFrame(self.sections_frame, fg_color="transparent")
                row.pack(fill="x", padx=8, pady=1)
                row.grid_columnconfigure(1, weight=1)

                number = ctk.CTkLabel(
                    row, text=section.get("num", ""), width=42,
                    anchor="e", font=theme.fonts['NORMAL'],
                    text_color=theme.SECONDARY_TEXT,
                )
                number.grid(row=0, column=0, padx=(2, 8), sticky="e")

                # Botón de navegación (guardamos referencia para resaltado)
                btn = ctk.CTkButton(row,
                              text=section.get("label", ""),
                              anchor="w", height=36, corner_radius=8,
                              fg_color="transparent", hover_color=theme.MUTED_BG,
                              text_color=theme.TEXT, font=theme.fonts['H2'],
                              command=lambda sid=section["id"]: self.on_nav(f"section:{sid}")
                              )
                btn.grid(row=0, column=1, sticky="ew")
                self._section_buttons[section['id']] = btn
                self._make_interactive(btn)

                # Botón eliminar (solo si no está bloqueada)
                if not section.get("locked"):
                    ctk.CTkButton(row, text="✕", width=28, height=28,
                                  fg_color="transparent", hover_color="#FEE2E2",
                                  text_color=theme.SECONDARY_TEXT,
                                  font=theme.fonts['SMALL'],
                                  command=lambda sid=section["id"]: self.on_nav(f"remove_section:{sid}")
                                  ).grid(row=0, column=2, padx=(4, 0))
                # reaplicar resaltado a la sección actualmente seleccionada
                if self._selected_section and self._selected_section in self._section_buttons:
                    self.highlight_section(self._selected_section)

    def update_categories(self, categories: list):
        pass

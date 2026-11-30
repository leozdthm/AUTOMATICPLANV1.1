"""
ui/widgets/sidebar.py
Sidebar de navegacion con secciones del proyecto.
"""
import customtkinter as ctk


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, on_nav):
        super().__init__(parent, width=220, corner_radius=0,
                         fg_color=("gray88", "gray15"))
        self.on_nav = on_nav
        self.grid_propagate(False)
        self._build()

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="transparent", height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(
            header, text="⚙ AutomaticPlant",
            font=ctk.CTkFont(size=15, weight="bold"), anchor="w"
        ).pack(side="left", padx=16, pady=16)

        self._separator()
        self._nav_label("MENÚ")
        self._nav_btn("🏠  Dashboard", "dashboard")
        self._nav_btn("⚙  Parametros", "params")

        self._separator()
        self._nav_label("SECCIONES")
        self.sections_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.sections_frame.pack(fill="x")

        default_sections = [
            ("Base Bid", [
                ("1.0  Clearing & Grubbing", "bb_clearing"),
                ("2.0  Site Work", "bb_sitework"),
                ("3.0  Vertical Construction", "bb_vertical"),
                ("4.0  Design After Award", "bb_design"),
            ]),
            ("Bid Option 1", [
                ("5.0  Interiors Package", "bo1_interiors"),
            ]),
        ]
        self._render_sections(default_sections)

        self._separator()
        self._nav_label("EXPORTAR")
        self._nav_btn("📄  Bidding Schedule", "bidding_schedule")
        self._nav_btn("📊  Breakdown", "breakdown")
        self._nav_btn("💾  Exportar Excel", "export_excel")

    def _separator(self):
        ctk.CTkFrame(self, height=1, fg_color=("gray75", "gray25")).pack(
            fill="x", padx=12, pady=6)

    def _nav_label(self, text: str):
        ctk.CTkLabel(
            self, text=text, font=ctk.CTkFont(size=10, weight="bold"),
            text_color=("gray50", "gray55"), anchor="w"
        ).pack(fill="x", padx=16, pady=(6, 2))

    def _nav_btn(self, text: str, target: str):
        btn = ctk.CTkButton(
            self, text=text, anchor="w", height=34, corner_radius=6,
            fg_color="transparent", hover_color=("gray80", "gray25"),
            text_color=("gray20", "gray85"), font=ctk.CTkFont(size=13),
            command=lambda t=target: self._on_click(t)
        )
        btn.pack(fill="x", padx=8, pady=1)
        return btn

    def _render_sections(self, sections_data):
        for group_name, items in sections_data:
            ctk.CTkLabel(
                self.sections_frame, text=f"  {group_name}",
                font=ctk.CTkFont(size=11), text_color=("gray45", "gray55"),
                anchor="w"
            ).pack(fill="x", padx=8, pady=(4, 0))

            for label, section_id in items:
                btn = ctk.CTkButton(
                    self.sections_frame, text=f"    {label}",
                    anchor="w", height=30, corner_radius=6,
                    fg_color="transparent", hover_color=("gray80", "gray25"),
                    text_color=("gray25", "gray80"), font=ctk.CTkFont(size=12),
                    command=lambda sid=section_id: self._on_click(f"section:{sid}")
                )
                btn.pack(fill="x", padx=8, pady=1)

    def _on_click(self, target: str):
        self.on_nav(target)

    def update_sections(self, sections: list):
        for widget in self.sections_frame.winfo_children():
            widget.destroy()

        groups = {}
        for s in sections:
            bid = s.get("bid", "Otros")
            groups.setdefault(bid, []).append((f"{s['num']}  {s['label']}", s["id"]))

        sections_data = [(bid, items) for bid, items in groups.items()]
        self._render_sections(sections_data)

    def update_categories(self, categories: list):
        pass

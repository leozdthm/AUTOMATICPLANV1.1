"""
ui/widgets/params_dialog.py — tema claro
"""
import customtkinter as ctk

from ui.widgets.dialog_base import BaseDialog


class ParamsDialog(BaseDialog):
    def __init__(self, parent, state):
        self.project_state = state
        super().__init__(parent, "Parámetros del Proyecto", "Estos valores se aplican a todos los ítems del proyecto", 420, 540)
        self._build()

    def _build(self):
        form = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=16,
                             border_width=1, border_color="#DDE3EE")
        form.pack(fill="x", padx=28, pady=(4, 8))

        fields = [
            ("% AIU",                 "aiu_pct",     round(self.project_state.aiu_pct*100, 2),    "%",   "Ej: 15"),
            ("% CD Financiado",       "fin_pct",     round(self.project_state.fin_pct*100, 2),    "%",   "Ej: 50"),
            ("Tasa mensual préstamo", "loan_rate",   round(self.project_state.loan_rate*100, 3),  "%",   "Ej: 1.5"),
            ("Meses de financiación", "loan_months", self.project_state.loan_months,              "mes", "Ej: 4"),
        ]
        self.entries = {}
        for label, key, default, suffix, _ in fields:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", pady=6)
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=label, anchor="w", font=ctk.CTkFont(size=14),
                         text_color="#374151", width=180).grid(row=0, column=0, sticky="w")
            entry = ctk.CTkEntry(row, height=38, width=100, justify="right",
                                  fg_color="#F8FAFC", border_color="#CBD5E1",
                                  text_color="#1E293B")
            entry.insert(0, str(default))
            entry.grid(row=0, column=1, sticky="e", padx=(8, 0))
            ctk.CTkLabel(row, text=suffix, width=36, font=ctk.CTkFont(size=13),
                         text_color="#94A3B8").grid(row=0, column=2, padx=(4, 0))
            self.entries[key] = entry

        for label, key, default, placeholder in [
            ("Contrato", "contract_number", self.project_state.contract_number,
             "Ej: W9127826SA003"),
            ("Orden / Referencia", "order_ref", self.project_state.order_ref,
             "Ej: SBH25002"),
        ]:
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", pady=6)
            row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(row, text=label, anchor="w", font=ctk.CTkFont(size=14),
                         text_color="#374151", width=180).grid(row=0, column=0, sticky="w")
            entry = ctk.CTkEntry(row, height=38, width=220, justify="right",
                                  fg_color="#F8FAFC", border_color="#CBD5E1",
                                  text_color="#1E293B", placeholder_text=placeholder)
            entry.insert(0, str(default))
            entry.grid(row=0, column=1, sticky="e", padx=(8, 0))
            self.entries[key] = entry

        self.preview_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13),
                                         text_color="#2563EB", wraplength=340)
        self.preview_lbl.pack(pady=(10, 0))
        self._update_preview()
        for e in self.entries.values():
            e.bind("<KeyRelease>", lambda ev: self._update_preview())

        self.error_lbl = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13),
                                       text_color="#DC2626")
        self.error_lbl.pack(pady=(4, 0))

        self._build_footer(confirm_text="Aplicar", confirm_command=self._confirm)

    def _update_preview(self):
        try:
            aiu    = float(self.entries["aiu_pct"].get()) / 100
            fin    = float(self.entries["fin_pct"].get()) / 100
            rate   = float(self.entries["loan_rate"].get()) / 100
            months = float(self.entries["loan_months"].get())
            cd = 1000
            self.preview_lbl.configure(
                text=f"Ejemplo con CD=$1,000 → AIU=${cd*aiu:.2f} | "
                     f"Financiación=${cd*fin*rate*months:.2f} | "
                     f"Total=${cd + cd*aiu + cd*fin*rate*months:.2f}")
        except:
            self.preview_lbl.configure(text="")

    def _confirm(self):
        try:
            aiu    = float(self.entries["aiu_pct"].get()) / 100
            fin    = float(self.entries["fin_pct"].get()) / 100
            rate   = float(self.entries["loan_rate"].get()) / 100
            months = int(self.entries["loan_months"].get())
            if not (0 < aiu < 1 and 0 < fin <= 1 and 0 < rate < 1 and months > 0):
                self.error_lbl.configure(text="Verifica que los valores estén en rangos válidos")
                return
            self.result = {"aiu_pct": aiu, "fin_pct": fin,
                           "loan_rate": rate, "loan_months": months,
                           "contract_number": self.entries["contract_number"].get().strip(),
                           "order_ref": self.entries["order_ref"].get().strip()}
            self.destroy()
        except ValueError:
            self.error_lbl.configure(text="Ingresa solo números válidos")

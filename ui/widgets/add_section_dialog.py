"""
ui/widgets/add_section_dialog.py
Dialog para agregar una nueva seccion personalizada.
"""
import customtkinter as ctk


class AddSectionDialog(ctk.CTkToplevel):
    def __init__(self, parent, existing_bids: list):
        super().__init__(parent)
        self.title("Nueva Sección")
        self.geometry("520x420")
        self.minsize(520, 420)
        self.resizable(False, False)
        self.configure(fg_color="#FFFFFF")
        self.grab_set()
        self.result = None
        self.existing_bids = existing_bids
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._build()
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - 260
        y = (self.winfo_screenheight() // 2) - 210
        self.geometry(f"520x420+{x}+{y}")

    def _build(self):
        ctk.CTkLabel(self, text="Nueva Sección",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#1E293B").pack(pady=(24, 4))
        ctk.CTkLabel(self, text="Agrega una nueva sección al proyecto",
                     font=ctk.CTkFont(size=12), text_color="#64748B").pack(pady=(0, 16))

        form = ctk.CTkFrame(self, fg_color="transparent")
        form.pack(fill="x", padx=32)

        # Nombre de la sección
        ctk.CTkLabel(form, text="Nombre de la sección", anchor="w",
                     font=ctk.CTkFont(size=12), text_color="#374151"
                     ).pack(fill="x", pady=(0, 4))
        self.name_entry = ctk.CTkEntry(form,
                                        placeholder_text="Ej: Electrical Work",
                                        height=36, fg_color="#F8FAFC",
                                        border_color="#CBD5E1", text_color="#1E293B")
        self.name_entry.pack(fill="x")
        self.name_entry.bind("<Return>", lambda _event: self._confirm())
        self.name_entry.focus()

        # Bid Group
        ctk.CTkLabel(form, text="Bid Group", anchor="w",
                     font=ctk.CTkFont(size=12), text_color="#374151"
                     ).pack(fill="x", pady=(12, 4))

        bid_options = self.existing_bids + ["+ Nuevo Bid Group..."]
        self.bid_var = ctk.StringVar(value=self.existing_bids[0] if self.existing_bids else "Base Bid")
        self.bid_combo = ctk.CTkComboBox(form, values=bid_options,
                                          variable=self.bid_var, height=36,
                                          fg_color="#F8FAFC", border_color="#CBD5E1",
                                          text_color="#1E293B", button_color="#E2E8F0",
                                          dropdown_fg_color="#FFFFFF",
                                          command=self._on_bid_change)
        self.bid_combo.pack(fill="x")

        # Campo para nuevo bid group (oculto por defecto)
        self.new_bid_frame = ctk.CTkFrame(form, fg_color="transparent")
        self.new_bid_entry = ctk.CTkEntry(self.new_bid_frame,
                                           placeholder_text="Nombre del nuevo Bid Group",
                                           height=36, fg_color="#F8FAFC",
                                           border_color="#CBD5E1", text_color="#1E293B")
        self.new_bid_entry.pack(fill="x", pady=(6, 0))
        self.new_bid_entry.bind("<Return>", lambda _event: self._confirm())

        # Separador
        ctk.CTkFrame(self, height=1, fg_color="#E2E8F0").pack(fill="x", pady=16)

        self.help_label = ctk.CTkLabel(self, text="Puedes crear una sección nueva o elegir un Bid Group existente.",
                                        font=ctk.CTkFont(size=11), text_color="#64748B")
        self.help_label.pack(pady=(0, 8))

        # Botones
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=24, pady=(0, 20))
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

    def _on_bid_change(self, val):
        if val == "+ Nuevo Bid Group...":
            self.new_bid_frame.pack(fill="x", padx=0, after=self.bid_combo)
            self.new_bid_entry.focus()
        else:
            self.new_bid_frame.pack_forget()

    def _cancel(self):
        self.result = None
        self.destroy()

    def _confirm(self):
        self.name_entry.configure(border_color="#CBD5E1")
        self.new_bid_entry.configure(border_color="#CBD5E1")

        name = self.name_entry.get().strip()
        if not name:
            self.name_entry.configure(border_color="#DC2626")
            self.help_label.configure(text="Falta el nombre de la sección.", text_color="#DC2626")
            return

        bid = self.bid_var.get()
        if bid == "+ Nuevo Bid Group...":
            bid = self.new_bid_entry.get().strip()
            if not bid:
                self.new_bid_entry.configure(border_color="#DC2626")
                self.help_label.configure(text="Falta el nombre del Bid Group.", text_color="#DC2626")
                return

        self.help_label.configure(text="Sección lista para crear.", text_color="#16A34A")
        self.result = {"label": name, "bid": bid}
        self.destroy()

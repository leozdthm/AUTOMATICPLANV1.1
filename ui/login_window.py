"""Login window for the Supabase membership MVP."""

import customtkinter as ctk

from core.auth_service import AuthError, SupabaseAuthService


class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.auth = SupabaseAuthService()
        self.session = None
        self.title("AutomaticPlant - Acceso")
        self.geometry("760x560")
        self.minsize(700, 520)
        self.resizable(False, False)
        self.configure(fg_color="#EEF4FA")
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self._build()
        self.after(10, self._center_window)

    def _center_window(self):
        """Place the login window in the center of the current screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        left = max(0, (screen_width - width) // 2)
        top = max(0, (screen_height - height) // 2)
        self.geometry(f"{width}x{height}+{left}+{top}")

    def _build(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        frame = ctk.CTkFrame(
            self, corner_radius=22, fg_color="#FFFFFF",
            border_width=1, border_color="#D8E3EF"
        )
        frame.grid(row=0, column=0, padx=34, pady=24, sticky="nsew")
        frame.grid_columnconfigure(0, weight=5)
        frame.grid_columnconfigure(1, weight=6)
        frame.grid_rowconfigure(0, weight=1)

        brand = ctk.CTkFrame(frame, corner_radius=18, fg_color="#123B66")
        brand.grid(row=0, column=0, padx=(8, 14), pady=8, sticky="nsew")
        brand.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            brand, text="AP", width=76, height=76, corner_radius=22,
            fg_color="#22D3EE", text_color="#123B66",
            font=ctk.CTkFont(size=30, weight="bold")
        ).grid(row=0, column=0, padx=34, pady=(64, 22))
        ctk.CTkLabel(
            brand, text="AutomaticPlant", text_color="#FFFFFF",
            font=ctk.CTkFont(size=25, weight="bold")
        ).grid(row=1, column=0, padx=20, pady=4)
        ctk.CTkLabel(
            brand, text="Presupuestos claros.\nDecisiones seguras.",
            text_color="#C7DDF2", justify="center",
            font=ctk.CTkFont(size=14),
        ).grid(row=2, column=0, padx=20, pady=(4, 18))
        ctk.CTkLabel(
            brand, text="Tu espacio de trabajo\nesta listo para continuar.",
            text_color="#8FB8D9", justify="center",
            font=ctk.CTkFont(size=11),
        ).grid(row=3, column=0, padx=20, pady=(0, 50))

        form = ctk.CTkFrame(frame, fg_color="#FFFFFF", corner_radius=0)
        form.grid(row=0, column=1, padx=(12, 34), pady=24, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            form, text="Bienvenido", text_color="#123B66",
            anchor="w", font=ctk.CTkFont(size=26, weight="bold")
        ).grid(row=0, column=0, sticky="w", pady=(20, 4))
        ctk.CTkLabel(
            form, text="Inicia sesion para acceder a tu proyecto",
            text_color="#64748B", anchor="w",
            font=ctk.CTkFont(size=13)
        ).grid(row=1, column=0, sticky="w", pady=(0, 28))

        ctk.CTkLabel(form, text="CORREO ELECTRONICO", text_color="#475569",
                     anchor="w", font=ctk.CTkFont(size=11, weight="bold"))\
            .grid(row=2, column=0, sticky="w", pady=(0, 6))
        self.email_entry = ctk.CTkEntry(
            form, height=46, placeholder_text="correo@empresa.com",
            corner_radius=10, border_color="#CBD5E1", fg_color="#F8FAFC",
            font=ctk.CTkFont(size=13)
        )
        self.email_entry.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        ctk.CTkLabel(form, text="CONTRASENA", text_color="#475569",
                     anchor="w", font=ctk.CTkFont(size=11, weight="bold"))\
            .grid(row=4, column=0, sticky="w", pady=(0, 6))
        self.password_entry = ctk.CTkEntry(
            form, height=46, placeholder_text="Ingresa tu contrasena", show="*",
            corner_radius=10, border_color="#CBD5E1", fg_color="#F8FAFC",
            font=ctk.CTkFont(size=13)
        )
        self.password_entry.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        self.password_entry.bind("<Return>", lambda _event: self._login())

        self.status_label = ctk.CTkLabel(
            form, text="", text_color="#DC2626", wraplength=300,
            anchor="w", justify="left", font=ctk.CTkFont(size=11)
        )
        self.status_label.grid(row=6, column=0, sticky="w", pady=(4, 10))
        self.login_button = ctk.CTkButton(
            form, text="Iniciar sesion  ->", height=46, corner_radius=10,
            fg_color="#2563EB", hover_color="#1D4ED8",
            font=ctk.CTkFont(size=13, weight="bold"), command=self._login
        )
        self.login_button.grid(row=7, column=0, sticky="ew", pady=(4, 14))
        ctk.CTkLabel(
            form, text="Acceso protegido por membresia activa",
            text_color="#94A3B8", font=ctk.CTkFont(size=10)
        ).grid(row=8, column=0, pady=(0, 8))
        self.email_entry.focus_set()

    def _login(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        if not email or not password:
            self.status_label.configure(text="Escribe tu correo y contrasena")
            return
        self.login_button.configure(state="disabled", text="Validando...")
        self.status_label.configure(text="")
        self.after(20, lambda: self._perform_login(email, password))

    def _perform_login(self, email, password):
        try:
            self.session = self.auth.login(email, password)
            self.destroy()
        except AuthError as error:
            self.status_label.configure(text=str(error))
            self.login_button.configure(state="normal", text="Iniciar sesion")

    def _cancel(self):
        self.session = None
        self.destroy()

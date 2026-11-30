import customtkinter as ctk
import ui.theme as theme


class BaseDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, subtitle, width=440, height=360):
        super().__init__(parent)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.configure(fg_color=theme.MUTED_BG)
        self.attributes("-topmost", True)
        self.transient(parent)
        self.grab_set()
        self.result = None

        self._build_header(subtitle)
        self.bind("<Escape>", lambda event: self.destroy())
        self.bind("<Return>", lambda event: self._confirm())

    def _build_header(self, subtitle):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(18, 10))
        ctk.CTkLabel(
            header,
            text=self.title(),
            font=theme.fonts['H1'],
            text_color=theme.TEXT,
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text=subtitle,
            font=theme.fonts['NORMAL'],
            text_color=theme.GRAY_TEXT,
        ).pack(anchor="w", pady=(2, 0))

    def _build_footer(self, confirm_text="Aceptar", confirm_command=None):
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=20)
        ctk.CTkButton(
            btn_frame,
            text="Cancelar",
            width=130,
            height=38,
            fg_color="transparent",
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            hover_color="#F1F5F9",
            command=self.destroy,
        ).pack(side="left", padx=6)
        ctk.CTkButton(
            btn_frame,
            text=confirm_text,
            width=160,
            height=38,
            fg_color=theme.PRIMARY,
            hover_color=theme.PRIMARY_HOVER,
            text_color="white",
            command=confirm_command or self._confirm,
        ).pack(side="left", padx=6)

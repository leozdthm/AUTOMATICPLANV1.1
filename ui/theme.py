# Theme tokens for AutomaticPlant UI
# Colors (hex)
BG = "#F0F4F8"             # ventana principal fondo
SURFACE = "#FFFFFF"        # tarjetas / surfaces
MUTED_BG = "#F8FAFC"       # inputs / subtle backgrounds
BORDER = "#E2E8F0"         # bordes sutiles
PRIMARY = "#2563EB"        # primary buttons
PRIMARY_HOVER = "#1D4ED8"
ACCENT = "#1D4ED8"          # links / accents
SUCCESS = "#16A34A"
SUCCESS_BG = "#DCFCE7"
INFO = "#1D4ED8"
WARNING = "#F59E0B"
DANGER = "#DC2626"
DANGER_BG = "#FEF2F2"
GRAY_TEXT = "#64748B"
TEXT = "#1E293B"
SECONDARY_TEXT = "#94A3B8"

# Fonts (created lazily to avoid requiring a Tk root at import time)
_font_specs = {
    'TITLE': (22, 'bold'),
    'H1': (19, 'bold'),
    'H2': (15, 'bold'),
    'NORMAL': (12, None),
    'SMALL': (10, None),
}

_fonts = {}

def _create_font(size, weight=None):
    # Import here so we don't touch tkinter before a root exists
    from customtkinter import CTkFont
    if weight:
        return CTkFont(size=size, weight=weight)
    return CTkFont(size=size)


class _FontsProxy(dict):
    def __getitem__(self, key):
        key = key.upper()
        if key in _fonts:
            return _fonts[key]
        spec = _font_specs.get(key)
        if not spec:
            raise KeyError(key)
        f = _create_font(*spec)
        _fonts[key] = f
        return f


# Expose a dict-like `fonts` that will instantiate CTkFont objects on demand.
fonts = _FontsProxy()

# Sizes
BTN_HEIGHT = 36
BTN_RADIUS = 10
CARD_RADIUS = 10

# Re-exports to keep usage simple
colors = dict(BG=BG, SURFACE=SURFACE, MUTED_BG=MUTED_BG, BORDER=BORDER,
              PRIMARY=PRIMARY, PRIMARY_HOVER=PRIMARY_HOVER, ACCENT=ACCENT,
              SUCCESS=SUCCESS, SUCCESS_BG=SUCCESS_BG, INFO=INFO, WARNING=WARNING,
              DANGER=DANGER, DANGER_BG=DANGER_BG, GRAY_TEXT=GRAY_TEXT, TEXT=TEXT,
              SECONDARY_TEXT=SECONDARY_TEXT)
# For convenience keep a `colors` dict and `fonts` proxy available
colors = dict(BG=BG, SURFACE=SURFACE, MUTED_BG=MUTED_BG, BORDER=BORDER,
              PRIMARY=PRIMARY, PRIMARY_HOVER=PRIMARY_HOVER, ACCENT=ACCENT,
              SUCCESS=SUCCESS, SUCCESS_BG=SUCCESS_BG, INFO=INFO, WARNING=WARNING,
              DANGER=DANGER, DANGER_BG=DANGER_BG, GRAY_TEXT=GRAY_TEXT, TEXT=TEXT,
              SECONDARY_TEXT=SECONDARY_TEXT)
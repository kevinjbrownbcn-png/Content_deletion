# --- theme.py ---
# Kevin's standard dark/light colour palette (see global CLAUDE.md) and the ttk
# styling helpers used to apply it to the Folder Cleaner GUI. Also persists the
# user's light/dark choice to a small JSON file next to the script/exe so it's
# remembered between launches.
import os
import sys
import json

if getattr(sys, 'frozen', False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(__file__)

SETTINGS_FILE = os.path.join(_BASE_DIR, "ui_settings.json")

FONT_FAMILY = "Segoe UI"

PALETTES = {
    "dark": {
        "bg": "#0f172a",       # Dark Obsidian Navy - core background
        "panel": "#1e293b",    # Deep Slate Gray - panels/cards
        "header": "#0b0f19",   # Charcoal Twilight - nav/header/footer underlay
        "accent": "#2dd4bf",   # Electric Teal - primary accent
        "muted": "#64748b",    # Cool Muted Steel - secondary text
        "border": "#30363d",   # Dark Grid Charcoal - borders/rules
        "text": "#f8fafc",     # Clean Off-White - main typography
        "success": "#10b981",
        "error": "#ef4444",
        "warning": "#f97316",
    },
    "light": {
        "bg": "#f8fafc",       # Clean Off-White - core background
        "panel": "#ffffff",    # Pure White - panels/cards
        "header": "#e2e8f0",   # Pale Slate - nav/header/footer underlay
        "accent": "#0d9488",   # Deep Teal - primary accent
        "muted": "#475569",    # Slate Gray - secondary text
        "border": "#cbd5e1",   # Light Grid Gray - borders/rules
        "text": "#0f172a",     # Dark Obsidian Navy - main typography
        "success": "#16a34a",
        "error": "#dc2626",
        "warning": "#ea580c",
    },
}


def load_theme_preference():
    """Returns the last-used theme name ('dark' or 'light'); defaults to dark."""
    try:
        with open(SETTINGS_FILE, 'r') as f:
            data = json.load(f)
            if data.get("theme") in PALETTES:
                return data["theme"]
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return "dark"


def save_theme_preference(theme_name):
    """Persists the chosen theme name so it's remembered on next launch."""
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump({"theme": theme_name}, f)
    except OSError:
        pass


def apply_theme(root, style, canvas, theme_name):
    """Applies a palette to the root window, ttk widgets, and the scroll canvas.

    Returns the resolved colour dict so callers can style any raw tk widgets
    (e.g. footer link labels) that ttk styling doesn't reach.
    """
    colors = PALETTES[theme_name]

    # 'clam' is the only built-in ttk theme that reliably honours custom
    # background/foreground colours on Windows.
    style.theme_use('clam')

    root.configure(bg=colors["bg"])
    canvas.configure(bg=colors["bg"], highlightthickness=0)

    style.configure("TFrame", background=colors["bg"])
    style.configure("TLabel", background=colors["bg"], foreground=colors["text"],
                     font=(FONT_FAMILY, 10))
    style.configure("TCheckbutton", background=colors["bg"], foreground=colors["text"],
                     font=(FONT_FAMILY, 10))
    style.map("TCheckbutton",
              background=[("active", colors["bg"])],
              foreground=[("active", colors["accent"])])

    style.configure("TButton", background=colors["panel"], foreground=colors["text"],
                     borderwidth=1, focuscolor=colors["accent"], font=(FONT_FAMILY, 10, "bold"))
    style.map("TButton",
              background=[("active", colors["accent"])],
              foreground=[("active", colors["header"])])

    style.configure("Vertical.TScrollbar", background=colors["panel"], troughcolor=colors["bg"],
                     bordercolor=colors["border"], arrowcolor=colors["text"])

    style.configure("Footer.TFrame", background=colors["header"])
    style.configure("Footer.TLabel", background=colors["header"], foreground=colors["muted"],
                     font=(FONT_FAMILY, 9))
    style.configure("FooterLink.TLabel", background=colors["header"], foreground=colors["accent"],
                     font=(FONT_FAMILY, 9, "bold"))

    return colors

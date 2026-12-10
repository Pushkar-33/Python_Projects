import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont

COLORS = {
    "bg": "#f6f8fc",
    "surface": "#ffffff",
    "primary": "#0b57d0",
    "primary_hover": "#0842a0",
    "compose": "#c2e7ff",
    "compose_hover": "#a8d8f8",
    "selected": "#d3e3fd",
    "hover": "#e8edf5",
    "search": "#e9eef6",
    "text": "#1f1f1f",
    "muted": "#5f6368",
    "read_text": "#444746",
    "border": "#dadce0",
    "danger": "#b3261e",
}

FONTS = {}


def _pick_family(root):
    families = set(tkfont.families(root))
    for name in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu",
                 "Noto Sans", "DejaVu Sans", "Arial"):
        if name in families:
            return name
    return "Helvetica"


def apply_theme(root):
    c = COLORS
    family = _pick_family(root)
    FONTS.update({
        "base": (family, 10),
        "bold": (family, 10, "bold"),
        "small": (family, 9),
        "title": (family, 14, "bold"),
        "subject": (family, 16),
        "brand": (family, 18, "bold"),
    })
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        try:
            tkfont.nametofont(name).configure(family=family, size=10)
        except tk.TclError:
            pass

    root.configure(bg=c["bg"])
    s = ttk.Style(root)
    s.theme_use("clam")

    s.configure(".", background=c["bg"], foreground=c["text"], font=FONTS["base"])
    s.configure("TFrame", background=c["bg"])
    s.configure("Surface.TFrame", background=c["surface"])
    s.configure("Card.TFrame", background=c["surface"], relief="solid",
                borderwidth=1, bordercolor=c["border"])

    s.configure("TLabel", background=c["bg"], foreground=c["text"])
    s.configure("Surface.TLabel", background=c["surface"])
    s.configure("SurfaceBold.TLabel", background=c["surface"], font=FONTS["bold"])
    s.configure("Muted.TLabel", background=c["bg"], foreground=c["muted"], font=FONTS["small"])
    s.configure("SurfaceMuted.TLabel", background=c["surface"], foreground=c["muted"], font=FONTS["small"])
    s.configure("Brand.TLabel", background=c["bg"], foreground=c["primary"], font=FONTS["brand"])
    s.configure("CardBrand.TLabel", background=c["surface"], foreground=c["primary"], font=FONTS["brand"])
    s.configure("Title.TLabel", background=c["surface"], font=FONTS["title"])
    s.configure("Subject.TLabel", background=c["surface"], font=FONTS["subject"])
    s.configure("Error.TLabel", background=c["surface"], foreground=c["danger"], font=FONTS["small"])

    def button(name, bg, fg, hover, padding=(14, 7), font=None, anchor="center", border=0):
        s.configure(name, background=bg, foreground=fg, borderwidth=border,
                    bordercolor=c["border"], lightcolor=bg, darkcolor=bg,
                    focuscolor=bg, padding=padding, anchor=anchor,
                    font=font or FONTS["base"], relief="flat")
        s.map(name, background=[("disabled", c["hover"]), ("active", hover)],
              lightcolor=[("active", hover)], darkcolor=[("active", hover)])

    button("Accent.TButton", c["primary"], "#ffffff", c["primary_hover"], font=FONTS["bold"])
    button("Compose.TButton", c["compose"], c["text"], c["compose_hover"], padding=(20, 12), font=FONTS["bold"])
    button("Nav.TButton", c["bg"], c["text"], c["hover"], padding=(16, 8), anchor="w")
    button("NavActive.TButton", c["selected"], c["text"], c["selected"], padding=(16, 8),
           anchor="w", font=FONTS["bold"])
    button("Ghost.TButton", c["surface"], c["text"], c["hover"], padding=(12, 6), border=1)
    button("Link.TButton", c["surface"], c["primary"], c["surface"], padding=(0, 4))

    for name, field in (("TEntry", c["surface"]), ("Search.TEntry", c["search"])):
        edge = c["border"] if name == "TEntry" else c["search"]
        s.configure(name, fieldbackground=field, bordercolor=edge, lightcolor=edge,
                    darkcolor=edge, padding=7, insertcolor=c["text"])
        s.map(name, bordercolor=[("focus", c["primary"])], lightcolor=[("focus", c["primary"])])

    s.configure("Treeview", background=c["surface"], fieldbackground=c["surface"],
                foreground=c["text"], rowheight=34, borderwidth=0, font=FONTS["base"])
    s.map("Treeview", background=[("selected", c["selected"])],
          foreground=[("selected", c["text"])])
    s.configure("Treeview.Heading", background=c["surface"], foreground=c["muted"],
                borderwidth=0, relief="flat", font=FONTS["small"], padding=(6, 6))
    s.map("Treeview.Heading", background=[("active", c["hover"])])
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    s.configure("TPanedwindow", background=c["bg"])
    s.configure("Sash", sashthickness=8, gripcount=0, background=c["bg"])
    s.configure("TScrollbar", background=c["bg"], troughcolor=c["surface"],
                bordercolor=c["surface"], arrowcolor=c["muted"], borderwidth=0)
    s.configure("TSeparator", background=c["border"])

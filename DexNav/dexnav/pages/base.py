import tkinter as tk

from .. import theme
from ..widgets import ScrollFrame


class Page(tk.Frame):
    """Base class: a titled page, scrollable by default. Build into `self.content`."""
    scrollable = True

    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG)
        self.app = app
        if self.scrollable:
            self.scroll = ScrollFrame(self, bg=theme.BG)
            self.scroll.pack(fill="both", expand=True)
            host = self.scroll.body
        else:
            host = self
        self.content = tk.Frame(host, bg=theme.BG)
        self.content.pack(fill="both", expand=True, padx=32, pady=(26, 24))

    def header(self, title: str, subtitle: str = ""):
        box = tk.Frame(self.content, bg=theme.BG)
        box.pack(fill="x")
        tk.Label(box, text=title, bg=theme.BG, fg=theme.TEXT, font=theme.font(24, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(box, text=subtitle, bg=theme.BG, fg=theme.MUTED, font=theme.font(11),
                     justify="left", wraplength=820).pack(anchor="w", pady=(2, 0))
        return box

    def on_show(self, **kwargs):
        """Called whenever the page is navigated to."""

    def on_index_ready(self):
        """Called after the Pokémon name list has been loaded."""


def section_label(parent, text, bg=None):
    return tk.Label(parent, text=text, bg=bg or theme.CARD, fg=theme.DIM, font=theme.font(9, "bold"))

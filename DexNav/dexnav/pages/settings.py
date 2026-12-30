import tkinter as tk

from .. import APP_NAME, __version__, theme
from ..widgets import Card, RoundedButton
from .base import Page, section_label


def human(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


class SettingsPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.header("Settings", "Cache and about.")

        c = Card(self.content)
        c.pack(fill="x", pady=(18, 0))
        section_label(c.inner, "POKÉDEX CACHE").pack(anchor="w")
        tk.Label(c.inner, text="Pokémon data and artwork are saved locally so searches are instant "
                               "and work offline for anything you've already looked up.",
                 bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), wraplength=760, justify="left"
                 ).pack(anchor="w", pady=(6, 8))
        self.path_lbl = tk.Label(c.inner, text="", bg=theme.CARD, fg=theme.TEXT, font=theme.font(10), anchor="w")
        self.path_lbl.pack(anchor="w")
        self.size_lbl = tk.Label(c.inner, text="", bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), anchor="w")
        self.size_lbl.pack(anchor="w", pady=(2, 4))
        self.save_lbl = tk.Label(c.inner, text="", bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), anchor="w")
        self.save_lbl.pack(anchor="w", pady=(0, 10))
        row = tk.Frame(c.inner, bg=theme.CARD)
        row.pack(anchor="w")
        RoundedButton(row, "Clear cache", command=self._clear, height=34, fill=theme.CARD_HI,
                      hover=theme.BORDER, border=theme.BORDER).pack(side="left")
        RoundedButton(row, "Refresh Pokémon list", command=self.app.reload_index, height=34).pack(side="left", padx=(8, 0))

        a = Card(self.content)
        a.pack(fill="x", pady=(18, 0))
        section_label(a.inner, "ABOUT").pack(anchor="w")
        tk.Label(a.inner, text=f"{APP_NAME} v{__version__}", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(15, "bold")).pack(anchor="w", pady=(6, 0))
        tk.Label(a.inner,
                 text="Type matchups with dual-type support, a full type chart, a Pokédex and a GameDex progress tracker.\n"
                      "Pokémon data from PokéAPI (pokeapi.co). Pokémon and Pokémon character names are "
                      "trademarks of Nintendo, Game Freak and Creatures Inc.; DexNav is an unofficial fan tool.",
                 bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), wraplength=760, justify="left"
                 ).pack(anchor="w", pady=(4, 0))

    def on_show(self, **_):
        self.path_lbl.configure(text=f"Location:  {self.app.api.cache}")
        self.size_lbl.configure(text=f"Size:  {human(self.app.api.cache_size())}")
        self.save_lbl.configure(text=f"GameDex progress is saved separately (clearing the cache keeps it):  "
                                     f"{self.app.progress.path}")

    def _clear(self):
        self.app.api.clear_cache()
        self.on_show()
        self.app.reload_index()

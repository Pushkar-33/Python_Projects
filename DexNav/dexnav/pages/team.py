import tkinter as tk

from .. import theme
from ..widgets import Card, Pill
from .base import Page


class TeamPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        top = self.header("Team Builder", "Build a balanced team of six and see where it's strong or exposed.")
        Pill(top, "COMING SOON", fg="#ffffff", fill=theme.ACCENT, padx=12, pady=4).pack(anchor="w", pady=(8, 0))

        card = Card(self.content, pad=24)
        card.pack(fill="x", pady=(20, 0))
        slots = tk.Frame(card.inner, bg=theme.CARD)
        slots.pack(pady=(6, 14))
        for i in range(6):
            c = tk.Canvas(slots, width=76, height=76, bg=theme.CARD, highlightthickness=0, bd=0)
            c.grid(row=0, column=i, padx=8)
            c.create_oval(4, 4, 72, 72, outline=theme.BORDER_HI, width=2, dash=(4, 4))
            c.create_text(38, 38, text="+", fill=theme.DIM, font=theme.font(24, "bold"))
        tk.Label(card.inner, text="This feature is on the roadmap", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(15, "bold")).pack()
        tk.Label(card.inner,
                 text="Planned: pick up to six Pokémon, see your team's combined weaknesses and resistances, "
                      "spot shared weak points and get type-coverage suggestions.",
                 bg=theme.CARD, fg=theme.MUTED, font=theme.font(11), wraplength=620, justify="center"
                 ).pack(pady=(6, 10))

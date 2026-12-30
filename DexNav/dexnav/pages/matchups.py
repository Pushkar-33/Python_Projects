import tkinter as tk

from .. import theme
from ..api import ApiError
from ..type_data import clean_types, title
from ..widgets import Card, DefenseSummary, RoundedButton, TypeGrid
from .base import Page, section_label


class MatchupsPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.types = ["fire", "flying"]
        self.label_text = ""
        self._req = 0
        self.header("Matchups",
                    "Pick your opponent's type (or two, for a dual type) - or load a Pokémon by name - "
                    "to see which attacking types hit it hardest.")

        row = tk.Frame(self.content, bg=theme.BG)
        row.pack(fill="x", pady=(18, 0))
        row.columnconfigure(0, weight=0, minsize=392)
        row.columnconfigure(1, weight=1)

        left = Card(row)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        top = tk.Frame(left.inner, bg=theme.CARD)
        top.pack(fill="x", pady=(0, 10))
        section_label(top, "OPPONENT'S TYPE(S)").pack(side="left")
        tk.Label(top, text="pick up to 2", bg=theme.CARD, fg=theme.DIM, font=theme.font(9)).pack(side="right")
        self.grid_ = TypeGrid(left.inner, command=self._pick)
        self.grid_.pack(anchor="w")

        section_label(left.inner, "LOAD A POKÉMON").pack(anchor="w", pady=(10, 6))
        erow = tk.Frame(left.inner, bg=theme.CARD)
        erow.pack(fill="x")
        ebox = tk.Frame(erow, bg=theme.CARD_HI, highlightthickness=1, highlightbackground=theme.BORDER,
                        highlightcolor=theme.ACCENT)
        ebox.pack(side="left", fill="x", expand=True, ipady=3)
        self.entry = tk.Entry(ebox, bg=theme.CARD_HI, fg=theme.TEXT, insertbackground=theme.TEXT,
                              relief="flat", bd=0, font=theme.font(11))
        self.entry.pack(fill="x", padx=10, pady=3)
        self.entry.bind("<Return>", lambda e: self._load())
        RoundedButton(erow, "Load", command=self._load, height=32, padx=16).pack(side="left", padx=(8, 0))
        self.status = tk.Label(left.inner, text="e.g. Charizard, 25 or Gengar", bg=theme.CARD,
                               fg=theme.DIM, font=theme.font(9), anchor="w", justify="left", wraplength=340)
        self.status.pack(fill="x", pady=(6, 0))

        right = Card(row)
        right.grid(row=0, column=1, sticky="nsew")
        self.title_lbl = tk.Label(right.inner, text="", bg=theme.CARD, fg=theme.TEXT,
                                  font=theme.font(16, "bold"), anchor="w")
        self.title_lbl.pack(fill="x")
        self.sub_lbl = tk.Label(right.inner, text="", bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), anchor="w")
        self.sub_lbl.pack(fill="x", pady=(0, 14))
        self.summary = DefenseSummary(right.inner, chip_w=108, chip_h=30)
        self.summary.pack(fill="x")

        self._refresh()

    def on_show(self, types=None, label=None, **_):
        if types is not None:
            self.types = clean_types(types)
            self.label_text = label or ""
            self._refresh()

    def _pick(self, t):
        self.label_text = ""
        if t in self.types:
            self.types.remove(t)
        else:
            self.types.append(t)
            if len(self.types) > 2:
                self.types.pop(0)
        self._refresh()

    def _refresh(self):
        self.grid_.set_selected(self.types)
        names = " / ".join(title(t) for t in self.types)
        if self.label_text:
            self.title_lbl.configure(text=self.label_text)
            self.sub_lbl.configure(text=names)
        else:
            self.title_lbl.configure(text=names or "No type selected")
            self.sub_lbl.configure(text="Dual type" if len(self.types) == 2 else
                                   ("Single type" if self.types else "Choose a type on the left"))
        self.summary.show(self.types)

    # ----------------------------------------------------------- pokemon load
    def _load(self):
        q = self.entry.get().strip()
        if not q:
            return
        self._req += 1
        token = self._req
        self.status.configure(text="Searching…", fg=theme.MUTED)
        self.app.run_async(lambda: self.app.api.resolve_pokemon(q),
                           ok=lambda p: self._loaded(token, p),
                           err=lambda e: self._failed(token, e))

    def _loaded(self, token, p):
        if token != self._req:
            return
        self.types = clean_types(p.types)
        self.label_text = f"{p.display}  #{p.id:04d}"
        self.status.configure(text=f"Loaded {p.display}.", fg=theme.GOOD)
        self._refresh()

    def _failed(self, token, e):
        if token != self._req:
            return
        msg = str(e) if isinstance(e, ApiError) else "Something went wrong."
        self.status.configure(text=msg, fg=theme.BAD)

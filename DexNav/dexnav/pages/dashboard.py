import tkinter as tk

from .. import icons, theme
from ..games import GAMES_BY_KEY
from ..type_data import TYPES
from ..widgets import (Card, DefenseSummary, FlowFrame, Pill, ProgressBar, RoundedButton, TypeChip,
                       TypePicker)
from .base import Page


def card_header(parent, title_text, subtitle, command):
    row = tk.Frame(parent, bg=theme.CARD)
    row.pack(fill="x", pady=(0, 12))
    box = tk.Frame(row, bg=theme.CARD)
    box.pack(side="left", fill="x", expand=True)
    tk.Label(box, text=title_text, bg=theme.CARD, fg=theme.TEXT, font=theme.font(15, "bold")).pack(anchor="w")
    tk.Label(box, text=subtitle, bg=theme.CARD, fg=theme.MUTED, font=theme.font(10)).pack(anchor="w")
    RoundedButton(row, "Open  ›", command=command, height=30, padx=14, fill=theme.CARD_HI,
                  hover=theme.BORDER, border=theme.BORDER, font_=theme.font(9, "bold")).pack(side="right")


class DashboardPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)

        # ---- welcome row ---------------------------------------------------
        top = tk.Frame(self.content, bg=theme.BG)
        top.pack(fill="x")
        box = tk.Frame(top, bg=theme.BG)
        box.pack(side="left")
        tk.Label(box, text="Welcome to DexNav!", bg=theme.BG, fg=theme.TEXT, font=theme.font(26, "bold")).pack(anchor="w")
        tk.Label(box, text="Your Pokémon type matchup companion.", bg=theme.BG, fg=theme.MUTED,
                 font=theme.font(12)).pack(anchor="w")
        self.status_holder = tk.Frame(top, bg=theme.BG)
        self.status_holder.pack(side="right", anchor="n")
        self.set_status("Connecting…")

        # ---- stats ---------------------------------------------------------
        stats = tk.Frame(self.content, bg=theme.BG)
        stats.pack(fill="x", pady=(18, 0))
        stats.columnconfigure(0, weight=1, uniform="s")
        stats.columnconfigure(1, weight=1, uniform="s")
        stats.columnconfigure(2, weight=1, uniform="s")
        self.total_lbl = self._stat(stats, 0, "pokedex", "Total Pokémon", "—")
        self._stat(stats, 1, "chart", "Total Types", "18")
        self._stat(stats, 2, "attack", "Type Matchups", "324")

        # ---- quick GameDex + matchups --------------------------------------
        row = tk.Frame(self.content, bg=theme.BG)
        row.pack(fill="x", pady=(14, 0))
        row.columnconfigure(0, weight=1, uniform="q")
        row.columnconfigure(1, weight=1, uniform="q")

        gc = Card(row, pad=18)
        gc.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        card_header(gc.inner, "GameDex", "Track every Pokémon you've caught.",
                    lambda: app.show_page("gamedex"))
        self.gd_body = tk.Frame(gc.inner, bg=theme.CARD)
        self.gd_body.pack(fill="x")

        dc = Card(row, pad=18)
        dc.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        card_header(dc.inner, "Matchups", "Find the best types to hit an opponent.",
                    lambda: app.show_page("matchups", types=[t for t in (self.t1.get(), self.t2.get()) if t]))
        pr2 = tk.Frame(dc.inner, bg=theme.CARD)
        pr2.pack(fill="x")
        pr2.columnconfigure(0, weight=1)
        pr2.columnconfigure(1, weight=1)
        tk.Label(pr2, text="OPPONENT TYPE 1", bg=theme.CARD, fg=theme.DIM, font=theme.font(9, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(pr2, text="OPPONENT TYPE 2 (OPTIONAL)", bg=theme.CARD, fg=theme.DIM, font=theme.font(9, "bold")).grid(row=0, column=1, sticky="w", padx=(10, 0))
        self.t1 = TypePicker(pr2, value="fire", command=lambda v: self._defend(), width=190)
        self.t1.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.t2 = TypePicker(pr2, value="flying", allow_none=True, none_text="No second type",
                             command=lambda v: self._defend(), width=190)
        self.t2.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(4, 0))
        self.dsum = DefenseSummary(dc.inner, chip_w=96, chip_h=28, include_neutral=False)
        self.dsum.pack(fill="x", pady=(14, 0))

        # ---- bottom row ----------------------------------------------------
        bottom = tk.Frame(self.content, bg=theme.BG)
        bottom.pack(fill="x", pady=(14, 0))
        for c in range(3):
            bottom.columnconfigure(c, weight=1, uniform="b")

        tc = Card(bottom, pad=18)
        tc.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        card_header(tc.inner, "Type Chart", "Explore all type matchups.", lambda: app.show_page("chart"))
        flow = FlowFrame(tc.inner, 100, 26, gap=6, bg=theme.CARD)
        flow.pack(fill="x")
        flow.set_items([TypeChip(flow, t, width=100, height=26,
                                 command=lambda tt: app.show_page("matchups", types=[tt])) for t in TYPES])

        pc = Card(bottom, pad=18)
        pc.grid(row=0, column=1, sticky="nsew", padx=7)
        card_header(pc.inner, "Pokédex", "Search any Pokémon.", lambda: app.show_page("pokedex"))
        ebox = tk.Frame(pc.inner, bg=theme.CARD_HI, highlightthickness=1, highlightbackground=theme.BORDER,
                        highlightcolor=theme.ACCENT)
        ebox.pack(fill="x", ipady=3)
        self.search = tk.Entry(ebox, bg=theme.CARD_HI, fg=theme.TEXT, insertbackground=theme.TEXT,
                               relief="flat", bd=0, font=theme.font(11))
        self.search.pack(fill="x", padx=10, pady=3)
        self.search.bind("<Return>", lambda e: self._search())
        tk.Label(pc.inner, text="Type a name or number and press Enter.", bg=theme.CARD, fg=theme.DIM,
                 font=theme.font(9)).pack(anchor="w", pady=(8, 0))

        bc = Card(bottom, pad=18)
        bc.grid(row=0, column=2, sticky="nsew", padx=(7, 0))
        head = tk.Frame(bc.inner, bg=theme.CARD)
        head.pack(fill="x", pady=(0, 12))
        box2 = tk.Frame(head, bg=theme.CARD)
        box2.pack(side="left", fill="x", expand=True)
        tk.Label(box2, text="Team Builder", bg=theme.CARD, fg=theme.TEXT, font=theme.font(15, "bold")).pack(anchor="w")
        tk.Label(box2, text="Build the perfect team.", bg=theme.CARD, fg=theme.MUTED, font=theme.font(10)).pack(anchor="w")
        Pill(head, "SOON", fill=theme.ACCENT).pack(side="right")
        slots = tk.Frame(bc.inner, bg=theme.CARD)
        slots.pack(anchor="w")
        for i in range(6):
            c = tk.Canvas(slots, width=34, height=34, bg=theme.CARD, highlightthickness=0, bd=0)
            c.grid(row=0, column=i, padx=(0, 6))
            c.create_oval(2, 2, 32, 32, outline=theme.BORDER_HI, width=2, dash=(3, 3))
        tk.Label(bc.inner, text="Coming in a future update.", bg=theme.CARD, fg=theme.DIM,
                 font=theme.font(9)).pack(anchor="w", pady=(10, 0))

        self._defend()
        self.refresh_gamedex()

    # ------------------------------------------------------------------ helpers
    def _stat(self, parent, col, icon, label, value):
        c = Card(parent, pad=14, radius=16)
        c.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 7, 0 if col == 2 else 7))
        row = tk.Frame(c.inner, bg=theme.CARD)
        row.pack(fill="x")
        if not hasattr(self, "_icons"):
            self._icons = []
        img = icons.nav_icon(icon, theme.ACCENT_HI, 26)
        self._icons.append(img)
        tk.Label(row, image=img, bg=theme.CARD).pack(side="left", padx=(2, 12))
        box = tk.Frame(row, bg=theme.CARD)
        box.pack(side="left")
        tk.Label(box, text=label, bg=theme.CARD, fg=theme.MUTED, font=theme.font(10)).pack(anchor="w")
        val = tk.Label(box, text=value, bg=theme.CARD, fg=theme.TEXT, font=theme.font(22, "bold"))
        val.pack(anchor="w")
        return val

    def set_status(self, text, online=None):
        for ch in self.status_holder.winfo_children():
            ch.destroy()
        color = theme.GOOD if online else (theme.BAD if online is False else theme.WARN)
        fill = theme.blend(color, theme.BG, 0.85)
        p = Pill(self.status_holder, f"●  {text}", fg=color, fill=fill, font_=theme.font(9, "bold"), padx=14, pady=5)
        p.pack()

    def on_index_ready(self):
        n = self.app.api.species_count()
        self.total_lbl.configure(text=f"{n:,}" if n else "—")

    def on_show(self, **_):
        self.refresh_gamedex()

    def refresh_gamedex(self):
        for ch in self.gd_body.winfo_children():
            ch.destroy()
        recent = self.app.progress.recent(3)
        if not recent:
            tk.Label(self.gd_body, text="Pick the game you're playing and tick off the Pokémon you've caught.",
                     bg=theme.CARD, fg=theme.MUTED, font=theme.font(10), wraplength=380,
                     justify="left").pack(anchor="w", pady=(2, 14))
            RoundedButton(self.gd_body, "Choose a game", command=lambda: self.app.show_page("gamedex"),
                          height=34, padx=18).pack(anchor="w")
            return
        for key, s in recent:
            game = GAMES_BY_KEY[key]
            row = tk.Frame(self.gd_body, bg=theme.CARD, cursor="hand2")
            row.pack(fill="x", pady=(0, 12))
            top = tk.Frame(row, bg=theme.CARD)
            top.pack(fill="x")
            dot = tk.Frame(top, bg=game.color, width=6, height=14)
            dot.pack(side="left", padx=(0, 8))
            title_lbl = tk.Label(top, text=game.title, bg=theme.CARD, fg=theme.TEXT, font=theme.font(11, "bold"))
            title_lbl.pack(side="left")
            cnt = tk.Label(top, text=f"{s['caught']} / {s['total']}", bg=theme.CARD, fg=theme.GOOD,
                           font=theme.font(10, "bold"))
            cnt.pack(side="right")
            sub = tk.Label(row, text=f"{s['variant']}  ·  {s['section']}", bg=theme.CARD, fg=theme.MUTED,
                           font=theme.font(9))
            sub.pack(anchor="w", pady=(2, 0))
            bar = ProgressBar(row, height=8, bg=theme.CARD)
            bar.pack(fill="x", pady=(6, 0))
            bar.set_ratio(s["caught"] / s["total"] if s["total"] else 0, game.color)
            widgets = [row, top, dot, title_lbl, cnt, sub, bar]
            if s.get("research_total"):
                rl = tk.Label(row, text=f"Research Lv. 10:  {s['research_done']} / {s['research_total']}",
                              bg=theme.CARD, fg=theme.WARN, font=theme.font(9, "bold"))
                rl.pack(anchor="w", pady=(6, 0))
                rbar = ProgressBar(row, height=8, color=theme.WARN, bg=theme.CARD)
                rbar.pack(fill="x", pady=(4, 0))
                rbar.set_ratio(s["research_done"] / s["research_total"], theme.WARN)
                widgets += [rl, rbar]
            for w in widgets:
                w.bind("<Button-1>", lambda e, k=key: self.app.show_page("gamedex", game=k))

    def _defend(self):
        types = [t for t in (self.t1.get(), self.t2.get()) if t]
        self.dsum.show(types)

    def _search(self):
        q = self.search.get().strip()
        if q:
            self.app.show_page("pokedex", query=q)
            self.search.delete(0, "end")

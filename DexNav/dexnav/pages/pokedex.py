import io
import random
import tkinter as tk
import webbrowser

from PIL import Image

from .. import icons, theme
from ..api import ApiError
from ..widgets import Card, DefenseSummary, RoundedButton, TypeChip
from .base import Page, section_label

ART_SIZE = 250


def stat_color(v: int) -> str:
    if v < 50:
        return "#f87171"
    if v < 80:
        return "#fbbf24"
    if v < 110:
        return "#34d399"
    return "#22d3ee"


class PokedexPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._req = 0
        self._art_ref = None
        self.pokemon = None
        self.header("Pokédex",
                    "Search any Pokémon by name or National Dex number to see its types, stats and "
                    "defensive matchups.")

        # search bar -----------------------------------------------------------
        sc = Card(self.content)
        sc.pack(fill="x", pady=(18, 0))
        row = tk.Frame(sc.inner, bg=theme.CARD)
        row.pack(fill="x")
        ebox = tk.Frame(row, bg=theme.CARD_HI, highlightthickness=1, highlightbackground=theme.BORDER,
                        highlightcolor=theme.ACCENT)
        ebox.pack(side="left", fill="x", expand=True, ipady=4)
        self.entry = tk.Entry(ebox, bg=theme.CARD_HI, fg=theme.TEXT, insertbackground=theme.TEXT,
                              relief="flat", bd=0, font=theme.font(13))
        self.entry.pack(fill="x", padx=12, pady=4)
        self.entry.bind("<KeyRelease>", self._on_key)
        self.entry.bind("<Return>", lambda e: self._search())
        self.entry.bind("<Down>", self._focus_list)
        self.entry.bind("<Escape>", lambda e: self._hide_suggestions())
        RoundedButton(row, "Search", command=self._search, height=38, padx=22).pack(side="left", padx=(10, 0))
        RoundedButton(row, "Random", command=self._random, height=38, padx=18, fill=theme.CARD_HI,
                      hover=theme.BORDER, border=theme.BORDER).pack(side="left", padx=(8, 0))

        self.sugg = tk.Listbox(sc.inner, bg=theme.CARD_HI, fg=theme.TEXT, selectbackground=theme.ACCENT,
                               selectforeground="#ffffff", activestyle="none", relief="flat", bd=0,
                               highlightthickness=0, font=theme.font(11), height=1, exportselection=False)
        self.sugg.bind("<Return>", self._pick_suggestion)
        self.sugg.bind("<ButtonRelease-1>", self._pick_suggestion)
        self.sugg.bind("<Escape>", lambda e: (self._hide_suggestions(), self.entry.focus_set()))
        self._matches = []
        self.status = tk.Label(sc.inner, text="", bg=theme.CARD, fg=theme.DIM, font=theme.font(10), anchor="w")
        self.status.pack(fill="x", pady=(8, 0))

        self.detail = tk.Frame(self.content, bg=theme.BG)
        self.detail.pack(fill="x", pady=(18, 0))
        self._placeholder()

    # ------------------------------------------------------------ lifecycle
    def on_show(self, query=None, **_):
        if query:
            self.entry.delete(0, "end")
            self.entry.insert(0, query)
            self._search()
        else:
            self.entry.focus_set()

    def on_index_ready(self):
        n = self.app.api.species_count()
        if n and not self.pokemon:
            self.status.configure(text=f"{n:,} Pokémon ready to search.", fg=theme.DIM)

    def _placeholder(self):
        for ch in self.detail.winfo_children():
            ch.destroy()
        card = Card(self.detail)
        card.pack(fill="x")
        tk.Label(card.inner, text="Search for a Pokémon above", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(15, "bold")).pack(pady=(24, 4))
        tk.Label(card.inner, text="Try “Charizard”, “Gengar” or “25”.", bg=theme.CARD, fg=theme.MUTED,
                 font=theme.font(11)).pack(pady=(0, 24))

    # ----------------------------------------------------------- suggestions
    def _on_key(self, e):
        if e.keysym in ("Return", "Down", "Up", "Escape", "Tab", "Shift_L", "Shift_R"):
            return
        text = self.entry.get().strip()
        self._matches = self.app.api.search(text, 8) if text else []
        if not self._matches:
            self._hide_suggestions()
            return
        self.sugg.delete(0, "end")
        for m in self._matches:
            self.sugg.insert("end", f"  #{m.id:04d}   {m.display}" if m.id < 10000 else f"         {m.display}")
        self.sugg.configure(height=len(self._matches))
        if not self.sugg.winfo_ismapped():
            self.sugg.pack(fill="x", pady=(8, 0), before=self.status)

    def _hide_suggestions(self):
        self.sugg.pack_forget()

    def _focus_list(self, _e):
        if self.sugg.winfo_ismapped():
            self.sugg.focus_set()
            self.sugg.selection_clear(0, "end")
            self.sugg.selection_set(0)
            self.sugg.activate(0)
        return "break"

    def _pick_suggestion(self, _e=None):
        sel = self.sugg.curselection()
        if not sel and _e is not None and hasattr(_e, "y"):
            idx = self.sugg.nearest(_e.y)
            sel = (idx,)
        if not sel:
            return
        m = self._matches[sel[0]]
        self._hide_suggestions()
        self.entry.delete(0, "end")
        self.entry.insert(0, m.display)
        self._fetch(m.id)

    # ----------------------------------------------------------------- fetch
    def _search(self):
        q = self.entry.get().strip()
        if not q:
            return
        self._hide_suggestions()
        self._fetch(q)

    def _random(self):
        pool = [e for e in self.app.api.index if e.id < 10000]
        if not pool:
            self.status.configure(text="The Pokémon list isn't loaded yet - check your connection.", fg=theme.BAD)
            return
        e = random.choice(pool)
        self.entry.delete(0, "end")
        self.entry.insert(0, e.display)
        self._hide_suggestions()
        self._fetch(e.id)

    def _fetch(self, query):
        self._req += 1
        token = self._req
        self.status.configure(text="Loading…", fg=theme.MUTED)
        self.app.run_async(lambda: self.app.api.resolve_pokemon(str(query)),
                           ok=lambda p: self._show_pokemon(token, p),
                           err=lambda e: self._failed(token, e))

    def _failed(self, token, e):
        if token != self._req:
            return
        msg = str(e) if isinstance(e, ApiError) else "Something went wrong."
        self.status.configure(text=msg, fg=theme.BAD)

    # ---------------------------------------------------------------- render
    def _show_pokemon(self, token, p):
        if token != self._req:
            return
        self.pokemon = p
        self.status.configure(text="", fg=theme.DIM)
        for ch in self.detail.winfo_children():
            ch.destroy()

        card = Card(self.detail, pad=20)
        card.pack(fill="x")
        inner = card.inner
        inner.columnconfigure(1, weight=1)

        # artwork
        art_box = tk.Frame(inner, bg=theme.CARD_HI, width=ART_SIZE + 20, height=ART_SIZE + 20)
        art_box.grid(row=0, column=0, sticky="n", padx=(0, 22))
        art_box.pack_propagate(False)
        self.art_lbl = tk.Label(art_box, text="Loading artwork…", bg=theme.CARD_HI, fg=theme.DIM,
                                font=theme.font(10))
        self.art_lbl.pack(expand=True)
        self._load_art(token, p)

        # info
        info = tk.Frame(inner, bg=theme.CARD)
        info.grid(row=0, column=1, sticky="nsew")
        tk.Label(info, text=f"#{p.id:04d}" if p.id < 10000 else "ALT FORM", bg=theme.CARD, fg=theme.DIM,
                 font=theme.font(11, "bold")).pack(anchor="w")
        tk.Label(info, text=p.display, bg=theme.CARD, fg=theme.TEXT, font=theme.font(28, "bold")).pack(anchor="w")
        trow = tk.Frame(info, bg=theme.CARD)
        trow.pack(anchor="w", pady=(8, 10))
        for t in p.types:
            TypeChip(trow, t, width=116, height=32).pack(side="left", padx=(0, 8))

        facts = tk.Frame(info, bg=theme.CARD)
        facts.pack(anchor="w", pady=(0, 10))
        for i, (k, v) in enumerate((("HEIGHT", f"{p.height_m:g} m"), ("WEIGHT", f"{p.weight_kg:g} kg"),
                                    ("ABILITIES", ", ".join(p.abilities) or "—"))):
            tk.Label(facts, text=k, bg=theme.CARD, fg=theme.DIM, font=theme.font(9, "bold")).grid(
                row=0, column=i, sticky="w", padx=(0, 26))
            tk.Label(facts, text=v, bg=theme.CARD, fg=theme.TEXT, font=theme.font(11, "bold")).grid(
                row=1, column=i, sticky="w", padx=(0, 26))

        total = sum(v for _, v in p.stats)
        for name, val in p.stats:
            self._stat_row(info, name, val)
        tk.Label(info, text=f"Base stat total  {total}", bg=theme.CARD, fg=theme.MUTED,
                 font=theme.font(10)).pack(anchor="w", pady=(4, 0))

        # buttons
        btns = tk.Frame(info, bg=theme.CARD)
        btns.pack(anchor="w", pady=(14, 0))
        RoundedButton(btns, "View matchups", height=36, padx=18,
                      command=lambda: self.app.show_page("matchups", types=p.types, label=f"{p.display}  #{p.id:04d}")
                      ).pack(side="left")
        RoundedButton(btns, "Pokémon DB ↗", height=36, padx=16, fill=theme.CARD_HI, hover=theme.BORDER,
                      border=theme.BORDER,
                      command=lambda: webbrowser.open(f"https://pokemondb.net/pokedex/{p.species}")
                      ).pack(side="left", padx=(8, 0))
        if p.id < 10000:
            RoundedButton(btns, "‹", height=36, padx=14, fill=theme.CARD_HI, hover=theme.BORDER,
                          border=theme.BORDER, command=lambda: self._step(p.id - 1)).pack(side="left", padx=(16, 0))
            RoundedButton(btns, "›", height=36, padx=14, fill=theme.CARD_HI, hover=theme.BORDER,
                          border=theme.BORDER, command=lambda: self._step(p.id + 1)).pack(side="left", padx=(6, 0))

        # defensive matchups
        mc = Card(self.detail)
        mc.pack(fill="x", pady=(18, 0))
        tk.Label(mc.inner, text="Defensive matchups", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(14, "bold")).pack(anchor="w")
        tk.Label(mc.inner, text="Damage multipliers taken from each attacking type.", bg=theme.CARD,
                 fg=theme.MUTED, font=theme.font(10)).pack(anchor="w", pady=(0, 12))
        summ = DefenseSummary(mc.inner, chip_w=108, chip_h=30, include_neutral=False)
        summ.pack(fill="x")
        summ.show(p.types)

    def _step(self, new_id):
        if 1 <= new_id < 10000:
            self.entry.delete(0, "end")
            self._fetch(new_id)

    def _stat_row(self, parent, name, val):
        row = tk.Frame(parent, bg=theme.CARD)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=name, width=4, anchor="w", bg=theme.CARD, fg=theme.MUTED,
                 font=theme.font(10, "bold")).pack(side="left")
        tk.Label(row, text=str(val), width=4, anchor="e", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(10, "bold")).pack(side="left", padx=(0, 8))
        bar = tk.Canvas(row, height=10, bg=theme.CARD, highlightthickness=0, bd=0)
        bar.pack(side="left", fill="x", expand=True)

        def draw(_e=None, bar=bar, val=val):
            w = bar.winfo_width()
            bar.delete("all")
            bar.create_rectangle(0, 2, w, 8, fill=theme.CARD_HI, outline="")
            bar.create_rectangle(0, 2, int(w * min(val, 255) / 255), 8, fill=stat_color(val), outline="")
        bar.bind("<Configure>", draw)

    def _load_art(self, token, p):
        def work():
            data = self.app.api.get_artwork(p)
            if not data:
                return None
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            img.thumbnail((ART_SIZE, ART_SIZE), Image.LANCZOS)
            return img

        def done(img):
            if token != self._req or not self.art_lbl.winfo_exists():
                return
            if img is None:
                self.art_lbl.configure(text="No artwork")
                return
            self._art_ref = icons.pil_to_photo(img)
            self.art_lbl.configure(image=self._art_ref, text="")

        def failed(_e):
            if token == self._req and self.art_lbl.winfo_exists():
                self.art_lbl.configure(text="Artwork unavailable offline")

        self.app.run_async(work, ok=done, err=failed)

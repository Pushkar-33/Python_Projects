"""GameDex: pick a game, see its regional Pokédex and tick off what you've caught."""
import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from .. import games, theme
from ..games import GAMES, GAMES_BY_KEY
from ..widgets import (Card, FlowFrame, Pill, ProgressBar, RoundedButton, Segmented, bg_of,
                       round_rect)
from .base import Page, section_label


# ============================================================ game picker tile
class GameTile(tk.Canvas):
    W, H = 270, 68

    def __init__(self, parent, game, command):
        super().__init__(parent, width=self.W, height=self.H, bg=bg_of(parent), highlightthickness=0,
                         bd=0, cursor="hand2")
        self.game = game
        self.command = command
        self.selected = False
        self.progress_text = ""
        self._hover = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<Button-1>", lambda e: self.command(self.game.key))
        self._draw()

    def _set_hover(self, on):
        self._hover = on
        self._draw()

    def set_selected(self, on):
        if on != self.selected:
            self.selected = on
            self._draw()

    def set_progress(self, text):
        if text != self.progress_text:
            self.progress_text = text
            self._draw()

    def _draw(self):
        self.delete("all")
        col = self.game.color
        if self.selected:
            fill, border, bw = theme.blend(theme.CARD_HI, col, 0.16), col, 2
        else:
            fill = theme.CARD_HI
            border = theme.BORDER_HI if self._hover else theme.BORDER
            bw = 1
        round_rect(self, 2, 2, self.W - 2, self.H - 2, 14, fill=fill, outline=border, width=bw)
        round_rect(self, 13, 15, 19, self.H - 15, 3, fill=col, outline="")
        self.create_text(32, 26, text=self.game.title, anchor="w", fill=theme.TEXT, font=theme.font(10, "bold"))
        self.create_text(32, 46, text=self.game.subtitle, anchor="w", fill=theme.MUTED, font=theme.font(9))
        if self.progress_text:
            self.create_text(self.W - 14, 46, text=self.progress_text, anchor="e", fill=theme.GOOD,
                             font=theme.font(9, "bold"))
        elif self.game.fan:
            self.create_text(self.W - 14, 46, text="FAN GAME", anchor="e", fill=col, font=theme.font(8, "bold"))


# ================================================================== checklist grid
class DexGrid(tk.Canvas):
    """All entries drawn on one canvas (fast even for 500+ Pokémon). Clicking a tile toggles it."""
    TILE_H = 46
    GAP = 8
    MIN_W = 214

    def __init__(self, parent, on_toggle):
        super().__init__(parent, bg=theme.CARD, highlightthickness=0, bd=0, height=10, cursor="hand2")
        self.on_toggle = on_toggle
        self.items = []
        self.checked = set()
        self.accent = theme.GOOD
        self._index = {}
        self._cols = 0
        self._tw = float(self.MIN_W)
        self._after = None
        self._font = tkfont.Font(font=theme.font(10, "bold"))
        self.bind("<Configure>", self._on_configure)
        self.bind("<Button-1>", self._click)

    # data ------------------------------------------------------------------
    def set_data(self, items, checked, accent=theme.GOOD):
        self.items = list(items)
        self.checked = checked
        self.accent = accent
        self._index = {e.slug: i for i, e in enumerate(self.items)}
        self._relayout(force=True)

    def redraw_slug(self, slug):
        i = self._index.get(slug)
        if i is not None:
            self.delete(f"t{i}")
            self._draw_tile(i)

    # layout ----------------------------------------------------------------
    def _on_configure(self, _e):
        if self._after:
            self.after_cancel(self._after)
        self._after = self.after(40, self._relayout)

    def _relayout(self, force=False):
        self._after = None
        width = self.winfo_width()
        if width <= 20:
            width = 720
        cols = max(1, (width + self.GAP) // (self.MIN_W + self.GAP))
        tw = (width - (cols - 1) * self.GAP) / cols
        if not force and cols == self._cols and abs(tw - self._tw) < 1:
            return
        self._cols, self._tw = cols, tw
        n = len(self.items)
        rows = math.ceil(n / cols) if n else 0
        self.configure(height=max(1, rows * (self.TILE_H + self.GAP) - self.GAP))
        self.delete("all")
        for i in range(n):
            self._draw_tile(i)

    def _fit(self, text, max_w):
        if self._font.measure(text) <= max_w:
            return text
        while len(text) > 1 and self._font.measure(text + "…") > max_w:
            text = text[:-1]
        return text + "…"

    def _draw_tile(self, i):
        e = self.items[i]
        row, col = divmod(i, self._cols)
        x = col * (self._tw + self.GAP)
        y = row * (self.TILE_H + self.GAP)
        w, h = self._tw, self.TILE_H
        tag = f"t{i}"
        on = e.slug in self.checked
        fill = theme.blend(theme.CARD_HI, self.accent, 0.16) if on else theme.CARD_HI
        border = self.accent if on else theme.BORDER
        round_rect(self, x + 1, y + 1, x + w - 1, y + h - 1, 12, fill=fill, outline=border, width=1, tags=tag)
        bx, by, bs = x + 12, y + (h - 22) / 2, 22
        if on:
            round_rect(self, bx, by, bx + bs, by + bs, 7, fill=self.accent, outline="", tags=tag)
            self.create_line(bx + 6, by + 11, bx + 10, by + 15, bx + 17, by + 7, fill="#10151c", width=3,
                             capstyle="round", joinstyle="round", tags=tag)
        else:
            round_rect(self, bx, by, bx + bs, by + bs, 7, fill=theme.CARD, outline=theme.BORDER_HI, width=2,
                       tags=tag)
        tx = x + 44
        self.create_text(tx, y + 15, text=f"#{e.number:03d}", anchor="w", fill=theme.DIM,
                         font=theme.font(8, "bold"), tags=tag)
        self.create_text(tx, y + 32, text=self._fit(e.name, w - 44 - 12), anchor="w",
                         fill="#ffffff" if on else theme.TEXT, font=theme.font(10, "bold"), tags=tag)

    # clicks ----------------------------------------------------------------
    def _hit(self, x, y):
        if self._cols < 1:
            return None
        step_x, step_y = self._tw + self.GAP, self.TILE_H + self.GAP
        col, row = int(x // step_x), int(y // step_y)
        if col < 0 or col >= self._cols or row < 0:
            return None
        if x - col * step_x > self._tw or y - row * step_y > self.TILE_H:
            return None
        i = row * self._cols + col
        return i if i < len(self.items) else None

    def _click(self, e):
        i = self._hit(e.x, e.y)
        if i is not None:
            self.on_toggle(self.items[i])


# ===================================================================== page
class GameDexPage(Page):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.game = None
        self.variant = None
        self.sec_idx = 0
        self.entries = []
        self.caught = set()
        self.research = set()
        self.filter = "all"
        self._built = False
        self._search_after = None
        self._note_text = ""
        self._status_text = ""

        self.header("GameDex", "Pick the game you're playing, then tick off every Pokémon you've caught "
                               "to see what's still missing. Everything works offline.")

        pc = Card(self.content)
        pc.pack(fill="x", pady=(18, 0))
        section_label(pc.inner, "YOUR GAME").pack(anchor="w", pady=(0, 10))
        self.flow = FlowFrame(pc.inner, GameTile.W, GameTile.H, gap=10, bg=theme.CARD)
        self.flow.pack(fill="x")
        tiles = [GameTile(self.flow, g, self._select_game) for g in GAMES]
        self.flow.set_items(tiles)
        self.tiles = {t.game.key: t for t in tiles}

        self.detail = tk.Frame(self.content, bg=theme.BG)
        self.detail.pack(fill="x", pady=(18, 0))
        empty = Card(self.detail)
        empty.pack(fill="x")
        tk.Label(empty.inner, text="Choose a game above", bg=theme.CARD, fg=theme.TEXT,
                 font=theme.font(15, "bold")).pack(pady=(22, 4))
        tk.Label(empty.inner, text="Its regional Pokédex will appear here, and your progress is saved "
                                   "automatically.", bg=theme.CARD, fg=theme.MUTED,
                 font=theme.font(11)).pack(pady=(0, 22))

    # ---------------------------------------------------------------- lifecycle
    def on_show(self, game=None, **_):
        self._refresh_tiles()
        if game and game in GAMES_BY_KEY:
            if self.game is None or self.game.key != game:
                self._select_game(game)
        elif self.game is None:
            last = self.app.progress.last_game()
            if last:
                self._select_game(last)

    def _refresh_tiles(self):
        for key, tile in self.tiles.items():
            s = self.app.progress.summary(key)
            tile.set_progress(f"{s['caught']} / {s['total']}" if s else "")

    # ------------------------------------------------------------------ detail UI
    def _ensure_detail(self):
        if self._built:
            return
        self._built = True
        for ch in self.detail.winfo_children():
            ch.destroy()
        card = Card(self.detail, pad=18)
        card.pack(fill="x")
        c = card.inner

        top = tk.Frame(c, bg=theme.CARD)
        top.pack(fill="x")
        self.title_lbl = tk.Label(top, text="", bg=theme.CARD, fg=theme.TEXT, font=theme.font(20, "bold"))
        self.title_lbl.pack(side="left")
        self.fan_holder = tk.Frame(top, bg=theme.CARD)
        self.fan_holder.pack(side="left", padx=(12, 0))

        self.variant_row = tk.Frame(c, bg=theme.CARD)
        self.variant_row.pack(fill="x")
        self.section_row = tk.Frame(c, bg=theme.CARD)
        self.section_row.pack(fill="x")

        # progress: caught (green) ...
        prow = tk.Frame(c, bg=theme.CARD)
        prow.pack(fill="x", pady=(16, 0))
        self.count_lbl = tk.Label(prow, text="", bg=theme.CARD, fg=theme.TEXT, font=theme.font(18, "bold"))
        self.count_lbl.pack(side="left")
        self.pct_lbl = tk.Label(prow, text="", bg=theme.CARD, fg=theme.GOOD, font=theme.font(18, "bold"))
        self.pct_lbl.pack(side="right")
        self.bar = ProgressBar(c, height=12, bg=theme.CARD)
        self.bar.pack(fill="x", pady=(8, 0))

        # ... and Research Level 10 (gold, Legends: Arceus only)
        self.research_box = tk.Frame(c, bg=theme.CARD)
        rrow = tk.Frame(self.research_box, bg=theme.CARD)
        rrow.pack(fill="x")
        self.rcount_lbl = tk.Label(rrow, text="", bg=theme.CARD, fg=theme.TEXT, font=theme.font(18, "bold"))
        self.rcount_lbl.pack(side="left")
        self.rpct_lbl = tk.Label(rrow, text="", bg=theme.CARD, fg=theme.WARN, font=theme.font(18, "bold"))
        self.rpct_lbl.pack(side="right")
        self.rbar = ProgressBar(self.research_box, height=12, color=theme.WARN, bg=theme.CARD)
        self.rbar.pack(fill="x", pady=(8, 0))
        self._research_shown = False

        self.ctl = tk.Frame(c, bg=theme.CARD)
        self.ctl.pack(fill="x", pady=(16, 0))
        self.filter_holder = tk.Frame(self.ctl, bg=theme.CARD)
        self.filter_holder.pack(side="left")
        RoundedButton(self.ctl, "Clear all", command=self._clear_all, height=32, padx=14, fill=theme.CARD_HI,
                      hover=theme.BORDER, border=theme.BORDER, font_=theme.font(9, "bold")).pack(side="right")
        RoundedButton(self.ctl, "Mark all", command=self._mark_all, height=32, padx=14, fill=theme.CARD_HI,
                      hover=theme.BORDER, border=theme.BORDER, font_=theme.font(9, "bold")
                      ).pack(side="right", padx=(0, 8))
        ebox = tk.Frame(self.ctl, bg=theme.CARD_HI, highlightthickness=1, highlightbackground=theme.BORDER,
                        highlightcolor=theme.ACCENT)
        ebox.pack(side="right", padx=(0, 12))
        self.search = tk.Entry(ebox, width=18, bg=theme.CARD_HI, fg=theme.TEXT, insertbackground=theme.TEXT,
                               relief="flat", bd=0, font=theme.font(11))
        self.search.pack(padx=10, pady=5)
        self.search.bind("<KeyRelease>", self._on_search_key)

        self.info_box = tk.Frame(c, bg=theme.CARD)
        self.info_box.pack(fill="x")
        self.note_lbl = tk.Label(self.info_box, text="", bg=theme.CARD, fg=theme.MUTED, font=theme.font(9),
                                 justify="left", anchor="w", wraplength=800)
        self.status_lbl = tk.Label(self.info_box, text="", bg=theme.CARD, fg=theme.MUTED, font=theme.font(10),
                                   anchor="w", justify="left", wraplength=760)

        gcard = Card(self.detail, pad=14)
        gcard.pack(fill="x", pady=(14, 0))
        self.hint_lbl = tk.Label(gcard.inner, text="", bg=theme.CARD, fg=theme.DIM, font=theme.font(9))
        self.hint_lbl.pack(anchor="w", pady=(0, 10))
        self.grid_ = DexGrid(gcard.inner, self._toggle)
        self.grid_.pack(fill="x")

    def _layout_info(self):
        self.note_lbl.pack_forget()
        self.status_lbl.pack_forget()
        if self._note_text:
            self.note_lbl.configure(text=self._note_text)
            self.note_lbl.pack(fill="x", pady=(10, 0))
        if self._status_text:
            self.status_lbl.configure(text=self._status_text)
            self.status_lbl.pack(fill="x", pady=(10, 0))

    def _build_filter(self):
        for ch in self.filter_holder.winfo_children():
            ch.destroy()
        if self.section.research:
            options = [("all", "All caught"), ("missing", "Not Lv. 10"), ("caught", "Lv. 10 done")]
        else:
            options = [("all", "All"), ("missing", "Missing"), ("caught", "Caught")]
        Segmented(self.filter_holder, options, self._set_filter, value=self.filter).pack(side="left")

    def _toggle_research_box(self):
        want = self.variant.has_research
        if want and not self._research_shown:
            self.research_box.pack(fill="x", pady=(14, 0), after=self.bar)
            self._research_shown = True
        elif not want and self._research_shown:
            self.research_box.pack_forget()
            self._research_shown = False

    def _rebuild_selectors(self):
        for row in (self.variant_row, self.section_row, self.fan_holder):
            for ch in row.winfo_children():
                ch.destroy()
        g = self.game
        self.title_lbl.configure(text=g.title)
        if g.fan:
            Pill(self.fan_holder, "FAN GAME", fill=theme.ACCENT_DIM).pack()
        if len(g.variants) > 1:
            tk.Label(self.variant_row, text="VERSION", bg=theme.CARD, fg=theme.DIM,
                     font=theme.font(9, "bold")).pack(anchor="w", pady=(12, 6))
            Segmented(self.variant_row, [(v.key, v.label) for v in g.variants], self._pick_variant,
                      value=self.variant.key).pack(anchor="w")
        if len(self.variant.sections) > 1:
            tk.Label(self.section_row, text="POKÉDEX", bg=theme.CARD, fg=theme.DIM,
                     font=theme.font(9, "bold")).pack(anchor="w", pady=(12, 6))
            Segmented(self.section_row, [(i, s.label) for i, s in enumerate(self.variant.sections)],
                      self._pick_section, value=self.sec_idx).pack(anchor="w")

    # ----------------------------------------------------------------- selection
    def _select_game(self, key):
        game = GAMES_BY_KEY[key]
        self.game = game
        saved = self.app.progress.last_variant(key)
        self.variant = next((v for v in game.variants if v.key == saved), game.variants[0])
        self.sec_idx = 0
        for k, tile in self.tiles.items():
            tile.set_selected(k == key)
        self.app.progress.set_last(key, self.variant.key)
        self._ensure_detail()
        self.filter = "all"
        self.search.delete(0, "end")
        self._rebuild_selectors()
        self._load_section()

    def _pick_variant(self, vkey):
        self.variant = next(v for v in self.game.variants if v.key == vkey)
        self.sec_idx = 0
        self.app.progress.set_last(self.game.key, self.variant.key)
        self._rebuild_selectors()
        self._load_section()

    def _pick_section(self, idx):
        self.sec_idx = idx
        self._load_section()

    # ------------------------------------------------------------------- loading
    @property
    def section(self):
        return self.variant.sections[self.sec_idx]

    def _load_section(self):
        section = self.section
        self.entries = games.load_section(section)
        self.caught = self.app.progress.caught(self.game.key, self.variant.key)
        self.research = self.app.progress.research(self.game.key, self.variant.key)
        self._note_text = section.note
        self.hint_lbl.configure(
            text=("Click a Pokémon to mark its research as Level 10" if section.research
                  else "Click a Pokémon to mark it as caught"))
        self._build_filter()
        self._toggle_research_box()
        self._apply_filter()
        self._update_progress()
        self._refresh_tiles()

    # ------------------------------------------------------------ filter / search
    def _set_filter(self, key):
        self.filter = key
        self._apply_filter()

    def _on_search_key(self, _e):
        if self._search_after:
            self.after_cancel(self._search_after)
        self._search_after = self.after(150, self._apply_filter)

    def _checked(self):
        return self.research if self.section.research else self.caught

    def _visible(self):
        q = self.search.get().strip().lower()
        research = self.section.research
        checked = self._checked()
        out = []
        for e in self.entries:
            if research and e.slug not in self.caught:        # research tab: caught Pokémon only
                continue
            got = e.slug in checked
            if (self.filter == "missing" and got) or (self.filter == "caught" and not got):
                continue
            if q and q not in e.name.lower() and q not in e.slug and q not in f"{e.number:03d}":
                continue
            out.append(e)
        return out

    def _apply_filter(self):
        self._search_after = None
        vis = self._visible()
        research = self.section.research
        self.grid_.set_data(vis, self._checked(), theme.WARN if research else theme.GOOD)
        if research and not any(e.slug in self.caught for e in self.entries):
            self._status_text = "Nothing here yet - mark Pokémon as caught in the Pokédex tab first."
        elif self.entries and not vis:
            self._status_text = "No Pokémon match your filter."
        else:
            self._status_text = ""
        self._layout_info()

    # ---------------------------------------------------------------- progress UI
    def _update_progress(self):
        total = len(self.entries)
        got = sum(1 for e in self.entries if e.slug in self.caught)
        pct = got / total if total else 0
        self.count_lbl.configure(text=f"{got} / {total} caught")
        self.pct_lbl.configure(text="Dex complete!" if got == total and total else f"{round(pct * 100)}%")
        self.bar.set_ratio(pct, theme.CYAN if got == total and total else theme.GOOD)
        research_summary = None
        if self.variant.has_research:
            done = sum(1 for e in self.entries if e.slug in self.research)
            rpct = done / total if total else 0
            self.rcount_lbl.configure(text=f"{done} / {total} at Research Level 10")
            self.rpct_lbl.configure(text="Research complete!" if done == total and total else f"{round(rpct * 100)}%")
            self.rbar.set_ratio(rpct, theme.CYAN if done == total and total else theme.WARN)
            research_summary = (done, total)
        self.app.progress.set_summary(self.game.key, self.variant.label, self.section.label, got, total,
                                      research=research_summary)

    def _toggle(self, entry):
        key = (self.game.key, self.variant.key, entry.slug)
        if self.section.research:
            self.app.progress.toggle_research(*key)
        else:
            self.app.progress.toggle(*key)
        if self.filter == "all" and not self.search.get().strip():
            self.grid_.redraw_slug(entry.slug)
        else:
            self._apply_filter()
        self._update_progress()
        self._refresh_tiles()

    def _bulk(self, on):
        slugs = [e.slug for e in self.entries]
        g, v = self.game.key, self.variant.key
        if self.section.research:
            self.app.progress.set_many_research(g, v, slugs, on)
        else:
            self.app.progress.set_many(g, v, slugs, on)
        self._apply_filter()
        self._update_progress()
        self._refresh_tiles()

    def _mark_all(self):
        if self.entries:
            self._bulk(True)

    def _clear_all(self):
        if not self.entries:
            return
        what = "Research Level 10 ticks" if self.section.research else "caught ticks"
        if not messagebox.askyesno("Clear progress",
                                   f"Remove every {what} in the {self.section.label} list "
                                   f"({self.variant.label})?"):
            return
        self._bulk(False)

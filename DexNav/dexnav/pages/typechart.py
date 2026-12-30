import tkinter as tk

from .. import icons, theme
from ..type_data import CHART, TYPES, describe, fmt_mult, title
from ..widgets import Card
from .base import Page

RED = "#ef5350"
TRI = "#9aa0bd"
CROSS = "#7f9bff"


class TypeChartPage(Page):
    scrollable = False

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.header("Type Chart",
                    "Rows are the attacking type, columns are the defending type. "
                    "Click any cell to see that defending type in Matchups.")
        # legend
        leg = tk.Frame(self.content, bg=theme.BG)
        leg.pack(fill="x", pady=(10, 8))
        for kind, text in (("se", "Super effective (2×)"), ("nve", "Not very effective (½×)"),
                           ("imm", "No effect (0×)"), ("n", "Normal (1×)")):
            c = tk.Canvas(leg, width=22, height=22, bg=theme.BG, highlightthickness=0, bd=0)
            c.pack(side="left")
            self._symbol(c, 11, 11, 7, kind, 2)
            tk.Label(leg, text=text, bg=theme.BG, fg=theme.MUTED, font=theme.font(10)).pack(side="left", padx=(2, 18))
        self.info = tk.Label(leg, text="", bg=theme.BG, fg=theme.TEXT, font=theme.font(10, "bold"))
        self.info.pack(side="right")

        card = Card(self.content, pad=10, fixed_height=True)
        card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(card.inner, bg=theme.CARD, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self._imgs = []
        self._geom = None
        self._after = None
        self.canvas.bind("<Configure>", self._schedule)
        self.canvas.bind("<Motion>", self._hover)
        self.canvas.bind("<Leave>", lambda e: self._clear_hover())
        self.canvas.bind("<Button-1>", self._click)

    # ---------------------------------------------------------------- drawing
    @staticmethod
    def _symbol(c, cx, cy, r, kind, w, tags="sym"):
        if kind == "se":
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=RED, width=w, tags=tags)
            d = max(1.5, r * 0.34)
            c.create_oval(cx - d, cy - d, cx + d, cy + d, fill=RED, outline="", tags=tags)
        elif kind == "nve":
            c.create_polygon(cx, cy - r, cx + r * 1.08, cy + r * 0.82, cx - r * 1.08, cy + r * 0.82,
                             outline=TRI, fill="", width=w, tags=tags)
        elif kind == "imm":
            q = r * 0.85
            c.create_line(cx - q, cy - q, cx + q, cy + q, fill=CROSS, width=w + 1, tags=tags)
            c.create_line(cx - q, cy + q, cx + q, cy - q, fill=CROSS, width=w + 1, tags=tags)
        else:
            c.create_oval(cx - 2, cy - 2, cx + 2, cy + 2, fill=theme.DIM, outline="", tags=tags)

    def _schedule(self, _e=None):
        if self._after:
            self.after_cancel(self._after)
        self._after = self.after(40, self._draw)

    def _draw(self):
        self._after = None
        c = self.canvas
        W, H = c.winfo_width(), c.winfo_height()
        if W < 100 or H < 100:
            return
        cell = max(16, min((W - 6) // 19, (H - 6) // 19))
        ox = max(3, (W - cell * 19) // 2)
        oy = 3
        self._geom = (ox, oy, cell)
        c.delete("all")
        self._imgs = []

        # alternating column stripes
        for j in range(18):
            if j % 2 == 0:
                c.create_rectangle(ox + (j + 1) * cell, oy + cell, ox + (j + 2) * cell, oy + 19 * cell,
                                   fill=theme.blend(theme.CARD, theme.CARD_HI, 0.55), outline="", tags="stripe")
        isz = int(cell * 0.78)
        for i, t in enumerate(TYPES):
            img = icons.type_icon(t, size=isz, badge=True)
            self._imgs.append(img)
            c.create_image(ox + (i + 1) * cell + cell / 2, oy + cell / 2, image=img)
            c.create_image(ox + cell / 2, oy + (i + 1) * cell + cell / 2, image=img)
        fs = max(6, cell // 5)
        c.create_text(ox + cell / 2, oy + cell / 2 - fs * 0.6, text="ATK ↓", fill=theme.DIM,
                      font=theme.font(fs, "bold"))
        c.create_text(ox + cell / 2, oy + cell / 2 + fs * 0.9, text="DEF →", fill=theme.DIM,
                      font=theme.font(fs, "bold"))

        r = cell * 0.26
        w = max(2, cell // 15)
        for i, atk in enumerate(TYPES):
            for j, dfn in enumerate(TYPES):
                m = CHART[atk][dfn]
                kind = "se" if m == 2 else "nve" if m == 0.5 else "imm" if m == 0 else "n"
                self._symbol(c, ox + (j + 1) * cell + cell / 2, oy + (i + 1) * cell + cell / 2, r, kind, w)

    # ------------------------------------------------------------ interaction
    def _cell_at(self, x, y):
        if not self._geom:
            return None
        ox, oy, cell = self._geom
        j = (x - ox) // cell - 1
        i = (y - oy) // cell - 1
        if 0 <= i < 18 and 0 <= j < 18:
            return int(i), int(j)
        return None

    def _hover(self, e):
        pos = self._cell_at(e.x, e.y)
        self.canvas.delete("hl")
        if pos is None:
            self.info.configure(text="")
            return
        i, j = pos
        ox, oy, cell = self._geom
        hi = theme.blend(theme.CARD_HI, theme.ACCENT, 0.28)
        self.canvas.create_rectangle(ox + cell, oy + (i + 1) * cell, ox + 19 * cell, oy + (i + 2) * cell,
                                     fill=hi, outline="", tags="hl")
        self.canvas.create_rectangle(ox + (j + 1) * cell, oy + cell, ox + (j + 2) * cell, oy + 19 * cell,
                                     fill=hi, outline="", tags="hl")
        self.canvas.create_rectangle(ox + (j + 1) * cell, oy + (i + 1) * cell, ox + (j + 2) * cell,
                                     oy + (i + 2) * cell, outline=theme.ACCENT_HI, width=2, tags="hl")
        self.canvas.tag_lower("hl", "sym")
        m = CHART[TYPES[i]][TYPES[j]]
        self.info.configure(text=f"{title(TYPES[i])} → {title(TYPES[j])}:  {fmt_mult(m)}  {describe(m)}")

    def _clear_hover(self):
        self.canvas.delete("hl")
        self.info.configure(text="")

    def _click(self, e):
        pos = self._cell_at(e.x, e.y)
        if pos:
            i, j = pos
            self.app.show_page("matchups", types=[TYPES[j]])

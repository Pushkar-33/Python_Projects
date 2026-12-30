"""Reusable custom-drawn widgets for the DexNav UI (rounded cards, chips, buttons...)."""
from __future__ import annotations

import math
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, List, Optional, Sequence

from . import icons, theme
from .type_data import (DEFENSE_ORDER, TYPES, TYPE_COLORS, fmt_mult, group_defense, title)


def bg_of(widget) -> str:
    try:
        return str(widget.cget("bg"))
    except tk.TclError:
        return theme.BG


def round_rect(canvas: tk.Canvas, x1, y1, x2, y2, r, **kw):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


# ======================================================================= Card
class Card(tk.Canvas):
    """Rounded panel. Put content in `card.inner`."""

    def __init__(self, parent, fill=theme.CARD, border=theme.BORDER, radius=18, pad=16,
                 border_width=1, fixed_height=False):
        super().__init__(parent, bg=bg_of(parent), highlightthickness=0, bd=0, width=10, height=10)
        self.fill, self.border, self.radius, self.pad = fill, border, radius, pad
        self.border_width = border_width
        self.fixed_height = fixed_height
        self._req_h = 10
        self.inner = tk.Frame(self, bg=fill)
        self._win = self.create_window(pad, pad, window=self.inner, anchor="nw")
        self.bind("<Configure>", self._on_resize)
        self.inner.bind("<Configure>", self._on_inner)
        self.after_idle(self._on_inner)          # safety net once all children exist

    def _on_resize(self, e):
        w, h = e.width, e.height
        self.delete("bg")
        round_rect(self, 1, 1, w - 2, h - 2, self.radius, fill=self.fill, outline=self.border,
                   width=self.border_width, tags="bg")
        self.tag_lower("bg")
        self.itemconfigure(self._win, width=max(1, w - 2 * self.pad))
        if self.fixed_height:
            self.itemconfigure(self._win, height=max(1, h - 2 * self.pad))

    def _on_inner(self, _e=None):
        if self.fixed_height:
            return
        try:
            h = self.inner.winfo_reqheight() + 2 * self.pad
        except tk.TclError:                      # card already destroyed
            return
        if h != self._req_h:
            self._req_h = h
            self.configure(height=h)

    def restyle(self, fill=None, border=None):
        """Change colours; also recolours direct label children of `inner`."""
        if fill:
            self.fill = fill
            self.inner.configure(bg=fill)
            for ch in self.inner.winfo_children():
                try:
                    ch.configure(bg=fill)
                except tk.TclError:
                    pass
        if border:
            self.border = border
        w, h = self.winfo_width(), self.winfo_height()
        if w > 2 and h > 2:
            self._on_resize(type("E", (), {"width": w, "height": h})())


# ======================================================================= Pill
class Pill(tk.Canvas):
    def __init__(self, parent, text, fg="#ffffff", fill=theme.ACCENT, font_=None, padx=10, pady=3):
        font_ = font_ or theme.font(8, "bold")
        f = tkfont.Font(font=font_)
        w = f.measure(text) + 2 * padx
        h = f.metrics("linespace") + 2 * pady
        super().__init__(parent, width=w, height=h, bg=bg_of(parent), highlightthickness=0, bd=0)
        round_rect(self, 0, 0, w - 1, h - 1, h / 2, fill=fill, outline="")
        self.create_text(w / 2, h / 2, text=text, fill=fg, font=font_)


# =============================================================== RoundedButton
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command: Optional[Callable] = None, fill=theme.ACCENT,
                 hover=theme.ACCENT_HI, fg="#ffffff", padx=18, height=36, font_=None,
                 border=""):
        self._font = font_ or theme.font(10, "bold")
        f = tkfont.Font(font=self._font)
        w = f.measure(text) + 2 * padx
        super().__init__(parent, width=w, height=height, bg=bg_of(parent), highlightthickness=0,
                         bd=0, cursor="hand2")
        self.text, self.command = text, command
        self.fill, self.hover, self.fg, self.border = fill, hover, fg, border
        self._bw, self._bh = w, height
        self._enabled = True
        self._draw(self.fill)
        self.bind("<Enter>", lambda e: self._enabled and self._draw(self.hover))
        self.bind("<Leave>", lambda e: self._draw(self.fill))
        self.bind("<ButtonRelease-1>", self._click)

    def _draw(self, fill):
        self.delete("all")
        if not self._enabled:
            fill = theme.blend(self.fill, theme.BG, 0.6)
        round_rect(self, 1, 1, self._bw - 2, self._bh - 2, self._bh / 2, fill=fill,
                   outline=self.border or fill, width=1)
        self.create_text(self._bw / 2, self._bh / 2, text=self.text, fill=self.fg, font=self._font)

    def _click(self, e):
        if self._enabled and 0 <= e.x <= self._bw and 0 <= e.y <= self._bh and self.command:
            self.command()

    def set_enabled(self, on: bool):
        self._enabled = on
        self.configure(cursor="hand2" if on else "arrow")
        self._draw(self.fill)

    def restyle(self, fill=None, hover=None, fg=None, border=None):
        if fill is not None:
            self.fill = fill
        if hover is not None:
            self.hover = hover
        if fg is not None:
            self.fg = fg
        if border is not None:
            self.border = border
        self._draw(self.fill)


# ================================================================== TypeChip
class TypeChip(tk.Canvas):
    """Coloured pill with a type icon and name. Optionally selectable."""

    def __init__(self, parent, type_name: str, text: Optional[str] = None, width=112, height=32,
                 command: Optional[Callable[[str], None]] = None, selectable=False, bg=None):
        super().__init__(parent, width=width, height=height, bg=bg or bg_of(parent),
                         highlightthickness=0, bd=0, cursor="hand2" if command else "")
        self.type = type_name
        self.text = text if text is not None else title(type_name)
        self.w, self.h = width, height
        self.command = command
        self.selectable = selectable
        self.selected = False
        self._hover = False
        self._bgc = bg or bg_of(parent)
        self._icon = icons.type_icon(type_name, size=max(14, height - 12), badge=False)
        self._draw()
        if command:
            self.bind("<Button-1>", lambda e: command(self.type))
            self.bind("<Enter>", self._enter)
            self.bind("<Leave>", self._leave)

    def _enter(self, _e):
        self._hover = True
        self._draw()

    def _leave(self, _e):
        self._hover = False
        self._draw()

    def set_selected(self, on: bool):
        if on != self.selected:
            self.selected = on
            self._draw()

    def _draw(self):
        self.delete("all")
        base = theme.shade(TYPE_COLORS[self.type], 0.82)
        outline = ""
        ow = 0
        fg = "#ffffff"
        if self.selectable:
            if self.selected:
                outline, ow = "#ffffff", 2
            else:
                base = theme.blend(base, self._bgc, 0.62 if not self._hover else 0.42)
                fg = theme.blend("#ffffff", self._bgc, 0.25)
        elif self._hover:
            base = theme.shade(base, 1.12)
        round_rect(self, 2, 2, self.w - 2, self.h - 2, self.h / 2, fill=base,
                   outline=outline, width=ow)
        ic = self._icon.height()
        self.create_image(self.h / 2 + 2, self.h / 2, image=self._icon)
        self.create_text(self.h / 2 + 2 + ic / 2 + 6, self.h / 2, text=self.text, anchor="w",
                         fill=fg, font=theme.font(10 if self.h >= 30 else 9, "bold"))


class TypeBadge(tk.Label):
    def __init__(self, parent, type_name, size=26, bg=None):
        self._img = icons.type_icon(type_name, size=size, badge=True)
        super().__init__(parent, image=self._img, bg=bg or bg_of(parent), bd=0)


# ================================================================ FlowFrame
class FlowFrame(tk.Frame):
    """Wraps equally-sized children onto as many rows as the width allows."""

    def __init__(self, parent, item_w: int, item_h: int, gap: int = 8, bg=None):
        super().__init__(parent, bg=bg or bg_of(parent), width=1, height=1)
        self.item_w, self.item_h, self.gap = item_w, item_h, gap
        self._items: List[tk.Widget] = []
        self._cols = 0
        self.grid_propagate(False)
        self.bind("<Configure>", lambda e: self._layout())

    def set_items(self, widgets: Sequence[tk.Widget]):
        for w in self._items:
            w.destroy()
        self._items = list(widgets)
        self._cols = 0
        self._layout(force=True)

    def _layout(self, force=False):
        width = self.winfo_width()
        if width <= 1:
            width = 480
        cols = max(1, (width + self.gap) // (self.item_w + self.gap))
        if cols == self._cols and not force:
            return
        self._cols = cols
        for i, w in enumerate(self._items):
            w.grid(row=i // cols, column=i % cols, padx=(0, self.gap), pady=(0, self.gap), sticky="nw")
        rows = max(1, math.ceil(len(self._items) / cols))
        self.configure(height=rows * (self.item_h + self.gap) - self.gap + 2)


# ================================================================== TypeGrid
class TypeGrid(tk.Frame):
    """All 18 types as selectable chips."""

    def __init__(self, parent, command: Callable[[str], None], cols=3, chip_w=114, chip_h=32):
        super().__init__(parent, bg=bg_of(parent))
        self.chips = {}
        for i, t in enumerate(TYPES):
            c = TypeChip(self, t, width=chip_w, height=chip_h, command=command, selectable=True)
            c.grid(row=i // cols, column=i % cols, padx=(0, 8), pady=(0, 8))
            self.chips[t] = c

    def set_selected(self, selected: Sequence[str]):
        for t, c in self.chips.items():
            c.set_selected(t in selected)


# ================================================================ TypePicker
class TypePicker(tk.Canvas):
    """Dropdown-style type chooser with a popup grid of all 18 types."""

    def __init__(self, parent, value: Optional[str] = "fire", command: Optional[Callable] = None,
                 allow_none=False, width=210, height=44, none_text="None"):
        super().__init__(parent, width=width, height=height, bg=bg_of(parent),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.value = value
        self.command = command
        self.allow_none = allow_none
        self.none_text = none_text
        self.w, self.h = width, height
        self._popup: Optional[tk.Toplevel] = None
        self._hover = False
        self._draw()
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.winfo_toplevel().bind("<Button-1>", self._outside_click, add="+")

    def get(self) -> Optional[str]:
        return self.value

    def set(self, value: Optional[str], notify=False):
        self.value = value
        self._draw()
        if notify and self.command:
            self.command(value)

    def _set_hover(self, on):
        self._hover = on
        self._draw()

    def _draw(self):
        self.delete("all")
        border = theme.BORDER_HI if (self._hover or self._popup) else theme.BORDER
        round_rect(self, 1, 1, self.w - 2, self.h - 2, 12, fill=theme.CARD_HI, outline=border, width=1)
        if self.value:
            self._img = icons.type_icon(self.value, size=self.h - 16, badge=True)
            self.create_image(10 + (self.h - 16) / 2, self.h / 2, image=self._img)
            self.create_text(self.h + 2, self.h / 2, text=title(self.value), anchor="w",
                             fill=theme.TEXT, font=theme.font(12, "bold"))
        else:
            self.create_text(14, self.h / 2, text=self.none_text, anchor="w", fill=theme.MUTED,
                             font=theme.font(12))
        cx, cy = self.w - 18, self.h / 2
        self.create_polygon(cx - 5, cy - 2, cx + 5, cy - 2, cx, cy + 4, fill=theme.MUTED, outline="")

    # popup -----------------------------------------------------------------
    def _toggle(self, _e=None):
        if self._popup is not None:
            self._close()
        else:
            self._open()

    def _open(self):
        top = tk.Toplevel(self)
        top.overrideredirect(True)
        try:
            top.attributes("-topmost", True)
        except tk.TclError:
            pass
        top.configure(bg=theme.BORDER_HI)
        inner = tk.Frame(top, bg=theme.CARD_HI)
        inner.pack(padx=1, pady=1)
        body = tk.Frame(inner, bg=theme.CARD_HI)
        body.pack(padx=10, pady=10)
        if self.allow_none:
            btn = RoundedButton(body, self.none_text, command=lambda: self._choose(None),
                                fill=theme.CARD, hover=theme.BORDER, fg=theme.MUTED, height=30)
            btn.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        for i, t in enumerate(TYPES):
            c = TypeChip(body, t, width=108, height=30, command=self._choose)
            c.grid(row=1 + i // 3, column=i % 3, padx=(0 if i % 3 == 0 else 6, 0), pady=3)
        top.update_idletasks()
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.h + 4
        top.geometry(f"+{x}+{y}")
        top.bind("<Escape>", lambda e: self._close())
        self._popup = top
        self._draw()

    def _choose(self, t):
        self._close()
        self.set(t, notify=True)

    def _close(self):
        if self._popup is not None:
            try:
                self._popup.destroy()
            except tk.TclError:
                pass
            self._popup = None
            self._draw()

    def _outside_click(self, e):
        if self._popup is not None and e.widget is not self:
            self._close()


# ============================================================ DefenseSummary
_DEF_STYLE = {
    4.0: ("Takes quadruple damage", "#ef4444", "#ffffff", theme.BAD),
    2.0: ("Takes double damage", "#f87171", "#2a0a0a", theme.BAD),
    1.0: ("Takes normal damage", "#475569", "#ffffff", theme.MUTED),
    0.5: ("Takes half damage", "#34d399", "#06281d", theme.GOOD),
    0.25: ("Takes quarter damage", "#10b981", "#04231a", theme.GOOD),
    0.0: ("Immune - takes no damage", "#38bdf8", "#04202e", theme.IMMUNE),
}


class DefenseSummary(tk.Frame):
    """Grouped weaknesses / resistances / immunities for one or two defending types."""

    def __init__(self, parent, chip_w=112, chip_h=30, include_neutral=True):
        super().__init__(parent, bg=bg_of(parent))
        self.chip_w, self.chip_h, self.include_neutral = chip_w, chip_h, include_neutral
        self._bg = bg_of(parent)

    def show(self, types: Sequence[str]):
        for ch in self.winfo_children():
            ch.destroy()
        types = [t for t in types if t]
        if not types:
            tk.Label(self, text="Pick one or two types to see their matchups.", bg=self._bg,
                     fg=theme.MUTED, font=theme.font(11)).pack(anchor="w", pady=8)
            return
        groups = group_defense(types)
        for m in DEFENSE_ORDER:
            names = groups.get(m, [])
            if not names or (m == 1.0 and not self.include_neutral):
                continue
            label, pill_fill, pill_fg, _col = _DEF_STYLE[m]
            row = tk.Frame(self, bg=self._bg)
            row.pack(fill="x", pady=(0, 6))
            head = tk.Frame(row, bg=self._bg)
            head.pack(fill="x")
            Pill(head, fmt_mult(m), fg=pill_fg, fill=pill_fill, font_=theme.font(10, "bold"),
                 padx=12, pady=3).pack(side="left")
            tk.Label(head, text=f"{label}  ·  {len(names)}", bg=self._bg, fg=theme.MUTED,
                     font=theme.font(10)).pack(side="left", padx=10)
            flow = FlowFrame(row, self.chip_w, self.chip_h, gap=8, bg=self._bg)
            flow.pack(fill="x", pady=(8, 0))
            flow.set_items([TypeChip(flow, t, width=self.chip_w, height=self.chip_h) for t in names])


# =============================================================== Segmented
class Segmented(tk.Frame):
    """Row of pill buttons where exactly one is selected."""

    def __init__(self, parent, options: Sequence, command: Callable, value=None, height=32, padx=16):
        super().__init__(parent, bg=bg_of(parent))
        self.command = command
        self.value = value
        self.buttons = {}
        for key, text in options:
            b = RoundedButton(self, text, command=lambda k=key: self._pick(k), height=height, padx=padx,
                              font_=theme.font(9, "bold"))
            b.pack(side="left", padx=(0, 6))
            self.buttons[key] = b
        self._paint()

    def _pick(self, key):
        self.set(key)
        self.command(key)

    def set(self, key):
        self.value = key
        self._paint()

    def _paint(self):
        for key, b in self.buttons.items():
            if key == self.value:
                b.restyle(fill=theme.ACCENT, hover=theme.ACCENT_HI, fg="#ffffff", border="")
            else:
                b.restyle(fill=theme.CARD_HI, hover=theme.BORDER, fg=theme.MUTED, border=theme.BORDER)


# ============================================================= ProgressBar
class ProgressBar(tk.Canvas):
    def __init__(self, parent, height=10, color=theme.GOOD, track=theme.CARD_HI, bg=None):
        super().__init__(parent, height=height, bg=bg or bg_of(parent), highlightthickness=0, bd=0)
        self._ratio = 0.0
        self._color = color
        self._track = track
        self._bar_h = height
        self.bind("<Configure>", lambda e: self._draw())

    def set_ratio(self, ratio: float, color: Optional[str] = None):
        self._ratio = max(0.0, min(1.0, ratio))
        if color:
            self._color = color
        self._draw()

    def _draw(self):
        w, h = self.winfo_width(), self._bar_h
        self.delete("all")
        if w <= 2:
            return
        round_rect(self, 0, 0, w - 1, h - 1, h / 2, fill=self._track, outline="")
        fw = int((w - 1) * self._ratio)
        if fw >= h:
            round_rect(self, 0, 0, fw, h - 1, h / 2, fill=self._color, outline="")
        elif fw > 0:
            self.create_oval(0, 0, h - 1, h - 1, fill=self._color, outline="")


# ============================================================== ScrollFrame
class ScrollFrame(tk.Frame):
    def __init__(self, parent, bg=theme.BG):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview,
                                  style="Dex.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=self.vbar.set)
        self.vbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", self._on_body)
        self.canvas.bind("<Configure>", self._on_canvas)

    def _on_body(self, _e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._toggle_bar()

    def _on_canvas(self, e):
        self.canvas.itemconfigure(self._win, width=e.width)
        self._toggle_bar()

    def _toggle_bar(self):
        need = self.body.winfo_reqheight() > self.canvas.winfo_height() + 1
        if need and not self.vbar.winfo_ismapped():
            self.vbar.pack(side="right", fill="y", before=self.canvas)
        elif not need and self.vbar.winfo_ismapped():
            self.vbar.pack_forget()
            self.canvas.yview_moveto(0)

    def scroll(self, units: int):
        if self.body.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(units, "units")


def install_mousewheel(root: tk.Misc):
    """One global handler; scrolls the ScrollFrame under the pointer."""
    def target(e):
        w = root.winfo_containing(e.x_root, e.y_root)
        while w is not None:
            if isinstance(w, ScrollFrame):
                return w
            w = getattr(w, "master", None)
        return None

    def on_wheel(e):
        sf = target(e)
        if sf:
            sf.scroll(-1 if e.delta > 0 else 1)

    def on_up(e):
        sf = target(e)
        if sf:
            sf.scroll(-1)

    def on_down(e):
        sf = target(e)
        if sf:
            sf.scroll(1)

    root.bind_all("<MouseWheel>", on_wheel)
    root.bind_all("<Button-4>", on_up)
    root.bind_all("<Button-5>", on_down)


def style_ttk(root: tk.Misc):
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure("Dex.Vertical.TScrollbar", gripcount=0, background=theme.ACCENT_DIM,
                 darkcolor=theme.BG, lightcolor=theme.BG, troughcolor=theme.BG,
                 bordercolor=theme.BG, arrowcolor=theme.BG, relief="flat", arrowsize=4, width=10)
    st.map("Dex.Vertical.TScrollbar", background=[("active", theme.ACCENT), ("pressed", theme.ACCENT)])


def label(parent, text, size=11, weight="normal", fg=theme.TEXT, bg=None, **kw):
    return tk.Label(parent, text=text, fg=fg, bg=bg or bg_of(parent), font=theme.font(size, weight), **kw)

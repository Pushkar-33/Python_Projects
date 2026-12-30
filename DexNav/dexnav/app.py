"""Main window: sidebar navigation, page stack, background worker."""
from __future__ import annotations

import queue
import threading
import traceback
import tkinter as tk
from typing import Callable, Dict, Optional

from . import APP_NAME, __version__, icons, paths, theme
from .api import ApiError, PokeAPI
from .games import ProgressStore
from .pages.dashboard import DashboardPage
from .pages.gamedex import GameDexPage
from .pages.matchups import MatchupsPage
from .pages.pokedex import PokedexPage
from .pages.settings import SettingsPage
from .pages.team import TeamPage
from .pages.typechart import TypeChartPage
from .widgets import Pill, install_mousewheel, style_ttk

NAV = [
    ("dashboard", "Dashboard", "dashboard"),
    ("matchups", "Matchups", "defense"),
    ("chart", "Type Chart", "chart"),
    ("pokedex", "Pokédex", "pokedex"),
    ("gamedex", "GameDex", "gamedex"),
    ("team", "Team Builder", "team"),
]


class NavItem(tk.Frame):
    ACTIVE_BG = "#1d1745"
    HOVER_BG = "#15112f"

    def __init__(self, parent, text, icon_name, command, badge: Optional[str] = None):
        super().__init__(parent, bg=theme.SIDEBAR, height=44, cursor="hand2")
        self.pack_propagate(False)
        self.command = command
        self.active = False
        self._icon_idle = icons.nav_icon(icon_name, theme.MUTED, 22)
        self._icon_on = icons.nav_icon(icon_name, theme.ACCENT_HI, 22)
        self.bar = tk.Frame(self, bg=theme.SIDEBAR, width=3)
        self.bar.pack(side="left", fill="y", pady=8)
        self.icon = tk.Label(self, image=self._icon_idle, bg=theme.SIDEBAR)
        self.icon.pack(side="left", padx=(14, 12))
        self.text = tk.Label(self, text=text, bg=theme.SIDEBAR, fg=theme.MUTED, font=theme.font(11, "bold"))
        self.text.pack(side="left")
        self.badge = None
        if badge:
            self.badge = Pill(self, badge, fill=theme.ACCENT_DIM, font_=theme.font(7, "bold"), padx=7, pady=2)
            self.badge.pack(side="right", padx=12)
        for w in (self, self.bar, self.icon, self.text) + ((self.badge,) if self.badge else ()):
            w.bind("<Button-1>", lambda e: self.command())
            w.bind("<Enter>", lambda e: self._paint(hover=True))
            w.bind("<Leave>", lambda e: self._paint(hover=False))
        self._paint()

    def set_active(self, on: bool):
        self.active = on
        self._paint()

    def _paint(self, hover=False):
        if self.active:
            bg, fg, img, bar = self.ACTIVE_BG, theme.TEXT, self._icon_on, theme.ACCENT
        elif hover:
            bg, fg, img, bar = self.HOVER_BG, theme.TEXT, self._icon_on, theme.SIDEBAR
        else:
            bg, fg, img, bar = theme.SIDEBAR, theme.MUTED, self._icon_idle, theme.SIDEBAR
        self.configure(bg=bg)
        self.bar.configure(bg=bar)
        self.icon.configure(bg=bg, image=img)
        self.text.configure(bg=bg, fg=fg)
        if self.badge is not None:
            self.badge.configure(bg=bg)


class DexNavApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.configure(bg=theme.BG)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1220, sw - 60), min(780, sh - 90)
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 3)}")
        self.minsize(min(1040, w), min(660, h))
        self._set_icon()
        style_ttk(self)
        install_mousewheel(self)

        self.api = PokeAPI()
        self.progress = ProgressStore()
        self._queue: "queue.Queue" = queue.Queue()
        self.after(40, self._poll)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_sidebar()

        right = tk.Frame(self, bg=theme.BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.stack = tk.Frame(right, bg=theme.BG)
        self.stack.grid(row=0, column=0, sticky="nsew")
        self.stack.rowconfigure(0, weight=1)
        self.stack.columnconfigure(0, weight=1)
        self._build_footer(right)

        self.pages: Dict[str, tk.Frame] = {}
        for key, cls in (("dashboard", DashboardPage), ("gamedex", GameDexPage), ("matchups", MatchupsPage),
                         ("chart", TypeChartPage), ("pokedex", PokedexPage), ("team", TeamPage),
                         ("settings", SettingsPage)):
            page = cls(self.stack, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page

        self.current = None
        self.show_page("dashboard")
        self.after(150, self.reload_index)

    # ------------------------------------------------------------------ chrome
    def _set_icon(self):
        try:
            self.iconbitmap(str(paths.asset("dexnav.ico")))
        except tk.TclError:
            try:
                self._icon_img = tk.PhotoImage(file=str(paths.asset("logo.png")))
                self.iconphoto(True, self._icon_img)
            except tk.TclError:
                pass

    def _build_sidebar(self):
        side = tk.Frame(self, bg=theme.SIDEBAR, width=236)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        side.grid_propagate(False)

        brand = tk.Frame(side, bg=theme.SIDEBAR)
        brand.pack(fill="x", padx=18, pady=(22, 20))
        self._logo = icons.logo_photo(46)
        tk.Label(brand, image=self._logo, bg=theme.SIDEBAR).pack(side="left")
        box = tk.Frame(brand, bg=theme.SIDEBAR)
        box.pack(side="left", padx=(12, 0))
        tk.Label(box, text=APP_NAME, bg=theme.SIDEBAR, fg=theme.TEXT, font=theme.font(20, "bold")).pack(anchor="w")
        tk.Label(box, text="Type matchups, simplified", bg=theme.SIDEBAR, fg=theme.DIM,
                 font=theme.font(8)).pack(anchor="w")

        self.nav: Dict[str, NavItem] = {}
        for key, text, icon in NAV:
            item = NavItem(side, text, icon, lambda k=key: self.show_page(k),
                           badge="SOON" if key == "team" else None)
            item.pack(fill="x", padx=10, pady=1)
            self.nav[key] = item

        tk.Frame(side, bg=theme.BORDER, height=1).pack(fill="x", padx=18, pady=14)
        item = NavItem(side, "Settings", "settings", lambda: self.show_page("settings"))
        item.pack(fill="x", padx=10, pady=1)
        self.nav["settings"] = item

        tk.Label(side, text=f"{APP_NAME} v{__version__}", bg=theme.SIDEBAR, fg=theme.DIM,
                 font=theme.font(9)).pack(side="bottom", pady=14)

    def _build_footer(self, parent):
        tk.Frame(parent, bg=theme.BORDER, height=1).grid(row=1, column=0, sticky="ew")
        foot = tk.Frame(parent, bg=theme.SIDEBAR, height=34)
        foot.grid(row=2, column=0, sticky="ew")
        foot.pack_propagate(False)
        self.dot = tk.Label(foot, text="●", bg=theme.SIDEBAR, fg=theme.WARN, font=theme.font(9))
        self.dot.pack(side="left", padx=(20, 6))
        self.status_lbl = tk.Label(foot, text="Starting…", bg=theme.SIDEBAR, fg=theme.MUTED, font=theme.font(9, "bold"))
        self.status_lbl.pack(side="left")
        tk.Label(foot, text="Type. Compare. Win.", bg=theme.SIDEBAR, fg=theme.DIM,
                 font=theme.font(9)).pack(side="right", padx=20)

    def set_status(self, text: str, color: str):
        self.dot.configure(fg=color)
        self.status_lbl.configure(text=text)

    # -------------------------------------------------------------- navigation
    def show_page(self, key: str, **kwargs):
        if key not in self.pages:
            return
        for k, item in self.nav.items():
            item.set_active(k == key)
        self.current = key
        self.pages[key].tkraise()
        self.pages[key].on_show(**kwargs)

    # -------------------------------------------------------- background work
    def run_async(self, fn: Callable, ok: Optional[Callable] = None, err: Optional[Callable] = None):
        def work():
            try:
                self._queue.put((ok, fn()))
            except Exception as exc:                       # noqa: BLE001 - reported to the UI
                self._queue.put((err, exc))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self):
        try:
            while True:
                cb, payload = self._queue.get_nowait()
                if cb:
                    try:
                        cb(payload)
                    except Exception:                       # noqa: BLE001
                        self.log_error(traceback.format_exc())
        except queue.Empty:
            pass
        self.after(50, self._poll)

    # ----------------------------------------------------------- pokemon index
    def reload_index(self):
        self.set_status("Loading Pokédex…", theme.WARN)
        self.pages["dashboard"].set_status("Connecting…")
        self.run_async(lambda: self.api.load_index(force=False), ok=self._index_ok, err=self._index_err)

    def _index_ok(self, index):
        n = self.api.species_count()
        self.set_status(f"Ready for battle!  ·  {n:,} Pokémon loaded", theme.GOOD)
        self.pages["dashboard"].set_status("Online", online=True)
        for page in self.pages.values():
            page.on_index_ready()

    def _index_err(self, exc):
        msg = str(exc) if isinstance(exc, ApiError) else "Couldn't load the Pokémon list."
        self.set_status("Offline mode  ·  type tools still work", theme.BAD)
        self.pages["dashboard"].set_status("Offline", online=False)
        self.pages["pokedex"].status.configure(text=msg, fg=theme.BAD)

    # ------------------------------------------------------------------ errors
    def log_error(self, text: str):
        try:
            with open(paths.data_dir() / "dexnav.log", "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass

    def report_callback_exception(self, exc, val, tb):
        self.log_error("".join(traceback.format_exception(exc, val, tb)))
        traceback.print_exception(exc, val, tb)

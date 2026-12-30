"""
ui_main.py - the complete Tkinter / ttk front-end for CampusFlow.

Structure
---------
CampusFlowApp      root window, theme + styles, switches between screens
LoginScreen        sign in / create account (role-based redirect)
Dashboard          sidebar + page area, built per role
  Pages            OverviewPage, BrowseEventsPage, MyRegistrationsPage,
                   ManageEventsPage, UsersPage
Dialogs            EventDialog, AttendeesDialog

If the optional `ttkthemes` package is installed, a dark base theme is used
(config.TTK_THEME); otherwise the built-in "clam" theme is used. Either way the
custom palette in config.PALETTE is applied on top, so the look stays consistent.
"""
from __future__ import annotations

import csv
import logging
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

import config
import validators
from auth import AuthError, AuthService, User
from database import Database, DatabaseError, event_status
from validators import ValidationError

try:  # optional dark-mode support
    from ttkthemes import ThemedTk

    _BaseTk = ThemedTk
except ImportError:  # pragma: no cover - depends on the environment
    ThemedTk = None
    _BaseTk = tk.Tk

log = logging.getLogger(__name__)
P = config.PALETTE


# =========================================================================== #
# Small helpers
# =========================================================================== #
def guard(parent, func, *args, **kwargs):
    """
    Run func(*args); on a known error show a messagebox.
    Returns (ok, result) so callers can stop on failure.
    """
    try:
        return True, func(*args, **kwargs)
    except (ValidationError, AuthError, DatabaseError) as exc:
        messagebox.showerror(config.APP_NAME, str(exc), parent=parent)
        return False, None


def page_header(parent, title: str, subtitle: str = "") -> ttk.Frame:
    frame = ttk.Frame(parent)
    frame.pack(fill="x", padx=28, pady=(26, 14))
    ttk.Label(frame, text=title, style="Title.TLabel").pack(anchor="w")
    if subtitle:
        ttk.Label(frame, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(3, 0))
    return frame


def make_tree(parent, columns, height: int = 10):
    """
    Build a Treeview with a scrollbar and click-to-sort headings.
    columns: list of (id, heading, width, anchor)
    Returns (container_frame, tree).
    """
    wrap = ttk.Frame(parent, style="Card.TFrame")
    ids = [c[0] for c in columns]
    tree = ttk.Treeview(wrap, columns=ids, show="headings", selectmode="browse", height=height)
    for cid, heading, width, anchor in columns:
        tree.column(cid, width=width, minwidth=50, anchor=anchor, stretch=True)
    scroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    tree.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")

    def sort_by(col: str, reverse: bool) -> None:
        def key(item):
            value = item[0]
            try:
                return (0, float(value.split("/")[0]))
            except ValueError:
                return (1, value.lower())

        rows = [(tree.set(iid, col), iid) for iid in tree.get_children("")]
        rows.sort(key=key, reverse=reverse)
        for index, (_, iid) in enumerate(rows):
            tree.move(iid, "", index)
        tree.heading(col, command=lambda: sort_by(col, not reverse))

    for cid, heading, _, _ in columns:
        tree.heading(cid, text=heading, command=lambda c=cid: sort_by(c, False))

    tree.tag_configure("past", foreground=P["muted"])
    tree.tag_configure("full", foreground=P["warning"])
    tree.tag_configure("mine", foreground=P["success"])
    return wrap, tree


def selected_id(tree: ttk.Treeview):
    sel = tree.selection()
    return int(sel[0]) if sel else None


def center_on(window: tk.Toplevel, parent) -> None:
    window.update_idletasks()
    top = parent.winfo_toplevel()
    x = top.winfo_rootx() + (top.winfo_width() - window.winfo_reqwidth()) // 2
    y = top.winfo_rooty() + (top.winfo_height() - window.winfo_reqheight()) // 3
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def pick_font_family(root) -> str:
    available = set(tkfont.families(root))
    for family in ("Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "Ubuntu", "DejaVu Sans", "Arial"):
        if family in available:
            return family
    return "Helvetica"


# =========================================================================== #
# Application window
# =========================================================================== #
class CampusFlowApp(_BaseTk):
    def __init__(self, db: Database, auth: AuthService):
        if ThemedTk is not None:
            super().__init__(theme=config.TTK_THEME)
        else:
            super().__init__()
        self.db = db
        self.auth = auth
        self.current_user: User | None = None
        self.current_screen: ttk.Frame | None = None

        self.title(f"{config.APP_NAME} - Campus Events Management")
        self.configure(bg=P["bg"])
        self.minsize(1000, 640)
        self._set_icon()
        self.font_family = pick_font_family(self)
        self._configure_styles()
        self._center(1180, 720)

        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.report_callback_exception = self._on_unhandled_error
        self.show_login()

    # -- setup -------------------------------------------------------------- #
    def _set_icon(self) -> None:
        icon = config.resource_path(config.ICON_RELATIVE)
        try:
            import os

            if os.path.isfile(icon):
                self.iconbitmap(icon)
        except tk.TclError:
            pass  # .ico is Windows-only; ignore elsewhere

    def _center(self, width: int, height: int) -> None:
        self.update_idletasks()
        x = max((self.winfo_screenwidth() - width) // 2, 0)
        y = max((self.winfo_screenheight() - height) // 3, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_styles(self) -> None:
        fam = self.font_family
        s = ttk.Style(self)
        if ThemedTk is None:
            s.theme_use("clam")

        base = (fam, 10)
        s.configure(
            ".", background=P["bg"], foreground=P["text"], fieldbackground=P["input"],
            bordercolor=P["border"], lightcolor=P["border"], darkcolor=P["border"],
            troughcolor=P["surface"], font=base,
        )

        # Frames
        s.configure("TFrame", background=P["bg"])
        s.configure("Card.TFrame", background=P["card"])
        s.configure("Sidebar.TFrame", background=P["sidebar"])
        s.configure("Brand.TFrame", background=P["accent_dark"])

        # Labels
        s.configure("TLabel", background=P["bg"], foreground=P["text"], font=base)
        s.configure("Title.TLabel", font=(fam, 20, "bold"))
        s.configure("H2.TLabel", font=(fam, 13, "bold"))
        s.configure("Muted.TLabel", foreground=P["muted"])
        s.configure("Card.TLabel", background=P["card"])
        s.configure("CardTitle.TLabel", background=P["card"], font=(fam, 15, "bold"))
        s.configure("CardH2.TLabel", background=P["card"], font=(fam, 18, "bold"))
        s.configure("CardMuted.TLabel", background=P["card"], foreground=P["muted"])
        s.configure("Stat.TLabel", background=P["card"], foreground=P["accent_hover"], font=(fam, 28, "bold"))
        s.configure("Field.TLabel", background=P["card"], foreground=P["muted"], font=(fam, 9, "bold"))
        s.configure("Sidebar.TLabel", background=P["sidebar"], foreground=P["text"])
        s.configure("SidebarBrand.TLabel", background=P["sidebar"], font=(fam, 17, "bold"))
        s.configure("SidebarMuted.TLabel", background=P["sidebar"], foreground=P["muted"], font=(fam, 9))
        s.configure("Brand.TLabel", background=P["accent_dark"], foreground="#ffffff", font=(fam, 11))
        s.configure("BrandTitle.TLabel", background=P["accent_dark"], foreground="#ffffff", font=(fam, 32, "bold"))
        s.configure("BrandHead.TLabel", background=P["accent_dark"], foreground="#ffffff", font=(fam, 16))

        # Buttons
        def button(name, bg, fg, hover, pressed, **extra):
            s.configure(name, background=bg, foreground=fg, borderwidth=0, relief="flat",
                        focusthickness=0, padding=(16, 9), font=(fam, 10, "bold"), **extra)
            s.map(name, background=[("disabled", P["border"]), ("pressed", pressed), ("active", hover)],
                  foreground=[("disabled", P["muted"])])

        button("TButton", P["surface"], P["text"], P["border"], P["border"])
        button("Accent.TButton", P["accent"], "#ffffff", P["accent_hover"], P["accent_dark"])
        button("Danger.TButton", P["danger"], "#ffffff", P["danger_hover"], P["danger"])
        button("Ghost.TButton", P["sidebar"], P["muted"], P["surface"], P["surface"])
        button("Nav.TButton", P["sidebar"], P["muted"], P["surface"], P["surface"], anchor="w")
        s.configure("Nav.TButton", padding=(18, 11), font=(fam, 10), anchor="w")
        button("NavActive.TButton", P["surface"], "#ffffff", P["surface"], P["surface"], anchor="w")
        s.configure("NavActive.TButton", padding=(18, 11), anchor="w")
        button("Link.TButton", P["card"], P["accent_hover"], P["card"], P["card"])
        s.configure("Link.TButton", padding=(4, 4))

        # Inputs
        s.configure("TEntry", fieldbackground=P["input"], foreground=P["text"],
                    insertcolor=P["text"], padding=7, borderwidth=1)
        s.map("TEntry", fieldbackground=[("disabled", P["surface"]), ("readonly", P["input"])],
              bordercolor=[("focus", P["accent"])], lightcolor=[("focus", P["accent"])],
              darkcolor=[("focus", P["accent"])])
        s.configure("TCombobox", fieldbackground=P["input"], background=P["surface"],
                    foreground=P["text"], arrowcolor=P["muted"], padding=6, borderwidth=1)
        s.map("TCombobox", fieldbackground=[("readonly", P["input"])],
              foreground=[("readonly", P["text"])],
              selectbackground=[("readonly", P["input"])],
              selectforeground=[("readonly", P["text"])],
              bordercolor=[("focus", P["accent"])])
        self.option_add("*TCombobox*Listbox.background", P["input"])
        self.option_add("*TCombobox*Listbox.foreground", P["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", P["accent"])
        self.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.option_add("*TCombobox*Listbox.font", (fam, 10))

        s.configure("TCheckbutton", background=P["bg"], foreground=P["muted"])
        s.map("TCheckbutton", background=[("active", P["bg"])], foreground=[("active", P["text"])])
        s.configure("Card.TCheckbutton", background=P["card"], foreground=P["muted"])
        s.map("Card.TCheckbutton", background=[("active", P["card"])], foreground=[("active", P["text"])])

        # Table
        s.configure("Treeview", background=P["card"], fieldbackground=P["card"], foreground=P["text"],
                    rowheight=32, borderwidth=0, font=base)
        s.map("Treeview", background=[("selected", P["accent_dark"])], foreground=[("selected", "#ffffff")])
        s.configure("Treeview.Heading", background=P["surface"], foreground=P["muted"],
                    font=(fam, 9, "bold"), relief="flat", padding=(8, 9), borderwidth=0)
        s.map("Treeview.Heading", background=[("active", P["border"])])
        s.configure("Vertical.TScrollbar", background=P["surface"], troughcolor=P["card"],
                    arrowcolor=P["muted"], bordercolor=P["card"], borderwidth=0)
        s.map("Vertical.TScrollbar", background=[("active", P["border"])])
        s.configure("TSeparator", background=P["border"])

    # -- screen switching ---------------------------------------------------- #
    def _swap(self, screen: ttk.Frame) -> None:
        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = screen
        screen.pack(fill="both", expand=True)
        self._fade_in()

    def _fade_in(self, step: int = 0) -> None:
        if not config.FADE_TRANSITIONS:
            return
        try:
            alpha = min(1.0, 0.80 + step * 0.05)
            self.attributes("-alpha", alpha)
            if alpha < 1.0:
                self.after(18, self._fade_in, step + 1)
        except tk.TclError:
            pass  # platform without window transparency

    def show_login(self) -> None:
        self.current_user = None
        self._swap(LoginScreen(self.container, self))

    def show_dashboard(self, user: User) -> None:
        self.current_user = user
        self._swap(Dashboard(self.container, self, user))

    def _on_unhandled_error(self, exc_type, exc, tb) -> None:
        log.error("Unhandled UI error", exc_info=(exc_type, exc, tb))
        messagebox.showerror(
            config.APP_NAME,
            f"Something unexpected went wrong:\n\n{exc}\n\nDetails were written to the log file.",
        )


# =========================================================================== #
# Login / registration
# =========================================================================== #
class LoginScreen(ttk.Frame):
    def __init__(self, parent, app: CampusFlowApp):
        super().__init__(parent)
        self.app = app
        self.mode = "login"

        # -- left brand panel
        brand = ttk.Frame(self, style="Brand.TFrame", width=420)
        brand.pack(side="left", fill="y")
        brand.pack_propagate(False)
        ttk.Label(brand, text="CampusFlow", style="BrandTitle.TLabel").pack(anchor="w", padx=44, pady=(130, 8))
        ttk.Label(brand, text="Every campus event,\nin one place.", style="BrandHead.TLabel",
                  justify="left").pack(anchor="w", padx=44)
        for line in ("Discover and join events in a click", "Organize events and track attendees",
                     "Real-time seat availability"):
            ttk.Label(brand, text=f"•  {line}", style="Brand.TLabel").pack(anchor="w", padx=44, pady=(16, 0))

        # -- right form panel
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)
        card = ttk.Frame(right, style="Card.TFrame", padding=(44, 38))
        card.place(relx=0.5, rely=0.5, anchor="center")

        self.heading = ttk.Label(card, style="CardTitle.TLabel")
        self.heading.grid(row=0, column=0, sticky="w")
        self.subheading = ttk.Label(card, style="CardMuted.TLabel")
        self.subheading.grid(row=1, column=0, sticky="w", pady=(2, 22))

        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.role_var = tk.StringVar(value=config.ROLE_STUDENT)

        ttk.Label(card, text="USERNAME", style="Field.TLabel").grid(row=2, column=0, sticky="w")
        self.username_entry = ttk.Entry(card, textvariable=self.username_var, width=36)
        self.username_entry.grid(row=3, column=0, sticky="ew", pady=(4, 14))

        ttk.Label(card, text="PASSWORD", style="Field.TLabel").grid(row=4, column=0, sticky="w")
        self.password_entry = ttk.Entry(card, textvariable=self.password_var, show="•", width=36)
        self.password_entry.grid(row=5, column=0, sticky="ew", pady=(4, 14))

        self.confirm_label = ttk.Label(card, text="CONFIRM PASSWORD", style="Field.TLabel")
        self.confirm_label.grid(row=6, column=0, sticky="w")
        self.confirm_entry = ttk.Entry(card, textvariable=self.confirm_var, show="•", width=36)
        self.confirm_entry.grid(row=7, column=0, sticky="ew", pady=(4, 14))

        self.role_label = ttk.Label(card, text="I AM A", style="Field.TLabel")
        self.role_label.grid(row=8, column=0, sticky="w")
        self.role_combo = ttk.Combobox(card, textvariable=self.role_var, values=config.SIGNUP_ROLES,
                                       state="readonly", width=34)
        self.role_combo.grid(row=9, column=0, sticky="ew", pady=(4, 14))

        self.show_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(card, text="Show password", variable=self.show_var, style="Card.TCheckbutton",
                        command=self._toggle_password).grid(row=10, column=0, sticky="w", pady=(0, 18))

        self.submit_btn = ttk.Button(card, style="Accent.TButton", command=self._submit)
        self.submit_btn.grid(row=11, column=0, sticky="ew")
        self.switch_btn = ttk.Button(card, style="Link.TButton", command=self._switch_mode, cursor="hand2")
        self.switch_btn.grid(row=12, column=0, pady=(14, 0))

        card.columnconfigure(0, weight=1)
        for widget in (self.username_entry, self.password_entry, self.confirm_entry):
            widget.bind("<Return>", lambda _e: self._submit())
        self._apply_mode()
        self.username_entry.focus_set()

    # -- behaviour ---------------------------------------------------------- #
    def _toggle_password(self) -> None:
        char = "" if self.show_var.get() else "•"
        self.password_entry.configure(show=char)
        self.confirm_entry.configure(show=char)

    def _switch_mode(self) -> None:
        self.mode = "register" if self.mode == "login" else "login"
        self._apply_mode()

    def _apply_mode(self) -> None:
        register_widgets = (self.confirm_label, self.confirm_entry, self.role_label, self.role_combo)
        if self.mode == "login":
            self.heading.configure(text="Welcome back")
            self.subheading.configure(text="Sign in to manage and join campus events")
            self.submit_btn.configure(text="Sign In")
            self.switch_btn.configure(text="New here? Create an account")
            for widget in register_widgets:
                widget.grid_remove()
        else:
            self.heading.configure(text="Create your account")
            self.subheading.configure(text="Join CampusFlow in less than a minute")
            self.submit_btn.configure(text="Create Account")
            self.switch_btn.configure(text="Already have an account? Sign in")
            for widget in register_widgets:
                widget.grid()
        self.password_var.set("")
        self.confirm_var.set("")

    def _submit(self) -> None:
        if self.mode == "login":
            ok, user = guard(self, self.app.auth.login, self.username_var.get(), self.password_var.get())
            if ok:
                self.app.show_dashboard(user)
            else:
                self.password_var.set("")
                self.password_entry.focus_set()
            return

        ok, user = guard(
            self, self.app.auth.register,
            self.username_var.get(), self.password_var.get(), self.confirm_var.get(), self.role_var.get(),
        )
        if ok:
            messagebox.showinfo(config.APP_NAME, f"Account created for {user.username}. You can sign in now.", parent=self)
            self.mode = "login"
            self._apply_mode()
            self.username_var.set(user.username)
            self.password_entry.focus_set()





# =========================================================================== #
# Dashboard shell (sidebar + pages)
# =========================================================================== #
class Page(ttk.Frame):
    """Base class for dashboard pages."""

    def __init__(self, parent, app: CampusFlowApp, user: User):
        super().__init__(parent)
        self.app = app
        self.user = user
        self.db = app.db
        self.build()

    def build(self) -> None:  # pragma: no cover - overridden
        raise NotImplementedError

    def refresh(self) -> None:  # pragma: no cover - overridden
        pass


class OverviewPage(Page):
    def build(self) -> None:
        subtitle = {
            config.ROLE_STUDENT: "Here is what is happening on campus.",
            config.ROLE_ORGANIZER: "A quick look at your events.",
            config.ROLE_TEACHER: "Your lab timetable and teaching schedule.",
            config.ROLE_ADMIN: "System-wide snapshot of CampusFlow.",
        }[self.user.role]
        page_header(self, f"Welcome, {self.user.username}", subtitle)

        self.cards = ttk.Frame(self)
        self.cards.pack(fill="x", padx=28)

        ttk.Label(self, text="Upcoming events", style="H2.TLabel").pack(anchor="w", padx=28, pady=(26, 10))
        wrap, self.tree = make_tree(self, [
            ("title", "Event", 260, "w"), ("date", "Date", 100, "w"), ("time", "Time", 70, "w"),
            ("venue", "Venue", 180, "w"), ("seats", "Seats", 80, "center"),
        ], height=8)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 28))

    def refresh(self) -> None:
        for child in self.cards.winfo_children():
            child.destroy()
        ok, stats = guard(self, self.db.get_stats, self.user.id, self.user.role)
        for index, (label, value) in enumerate(stats if ok else []):
            card = ttk.Frame(self.cards, style="Card.TFrame", padding=(22, 18))
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 14, 0))
            self.cards.columnconfigure(index, weight=1, uniform="stat")
            ttk.Label(card, text=str(value), style="Stat.TLabel").pack(anchor="w")
            ttk.Label(card, text=label, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))

        self.tree.delete(*self.tree.get_children())
        ok, events = guard(self, self.db.list_events, upcoming_only=True)
        for ev in (events if ok else [])[:8]:
            self.tree.insert("", "end", iid=str(ev["id"]), values=(
                ev["title"], ev["date"], ev["time"], ev["venue"],
                f"{ev['registered_count']}/{ev['max_capacity']}"))

class LabSchedulePage(Page):
    """Create/view lab sessions with teacher and room clash detection."""
    def build(self) -> None:
        self.can_manage = self.user.role in (config.ROLE_ADMIN, config.ROLE_TEACHER)
        page_header(
            self, "Lab Timetable",
            "Schedule practical sessions and prevent teacher/room clashes."
            if self.can_manage else "View scheduled lab sessions."
        )
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=28, pady=(0, 12))
        if self.can_manage:
            ttk.Button(bar, text="Schedule Lab", style="Accent.TButton",
                       command=self._new).pack(side="right")
        ttk.Button(bar, text="Refresh", command=self.refresh).pack(side="right", padx=(0, 8))

        wrap, self.tree = make_tree(self, [
            ("course", "Course / Lab", 220, "w"),
            ("date", "Date", 95, "w"),
            ("start", "Start", 70, "center"),
            ("end", "End", 70, "center"),
            ("room", "Room", 120, "w"),
            ("teacher", "Teacher", 140, "w"),
            ("capacity", "Capacity", 80, "center"),
        ], height=15)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        self.delete_btn = ttk.Button(bar, text="Delete Selected", style="Danger.TButton",
                                     command=self._delete)
        if self.can_manage:
            self.delete_btn.pack(side="left")
            self.delete_btn.state(["disabled"])
            self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())
        self.sessions = {}

    def refresh(self) -> None:
        teacher_id = self.user.id if self.user.role == config.ROLE_TEACHER else None
        ok, rows = guard(self, self.db.list_lab_sessions, teacher_id=teacher_id)
        self.sessions = {r["id"]: r for r in (rows if ok else [])}
        self.tree.delete(*self.tree.get_children())
        for row in self.sessions.values():
            self.tree.insert("", "end", iid=str(row["id"]), values=(
                row["course_name"], row["session_date"], row["start_time"], row["end_time"],
                row["room"], row["teacher_name"], row["capacity"]))
        if self.can_manage:
            self._update_buttons()

    def _update_buttons(self) -> None:
        state = ["!disabled"] if selected_id(self.tree) is not None else ["disabled"]
        self.delete_btn.state(state)

    def _new(self) -> None:
        teachers = []
        if self.user.role == config.ROLE_ADMIN:
            ok, teachers = guard(self, self.db.list_teachers)
            if not ok or not teachers:
                messagebox.showwarning(config.APP_NAME,
                    "Create at least one user with the Teacher role first.", parent=self)
                return
        data = LabSessionDialog(self, teachers, self.user.id if self.user.role == config.ROLE_TEACHER else None).show()
        if not data:
            return
        teacher_id = data.pop("teacher_id")
        guard(self, self.db.create_lab_session, teacher_id=teacher_id, **data)
        self.refresh()

    def _delete(self) -> None:
        session_id = selected_id(self.tree)
        if not session_id:
            return
        row = self.sessions.get(session_id)
        if not row:
            return
        if not messagebox.askyesno(config.APP_NAME,
            f"Delete \"{row['course_name']}\" on {row['session_date']}?", parent=self):
            return
        guard(self, self.db.delete_lab_session, session_id)
        self.refresh()

# --------------------------------------------------------------------------- #
# Student pages
# --------------------------------------------------------------------------- #
class BrowseEventsPage(Page):
    def build(self) -> None:
        page_header(self, "Browse Events", "Find something to do and reserve your seat.")

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=28, pady=(0, 12))
        self.search_var = tk.StringVar()
        ttk.Label(bar, text="Search", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        search = ttk.Entry(bar, textvariable=self.search_var, width=30)
        search.pack(side="left")
        search.bind("<KeyRelease>", self._debounced_refresh)
        self._after_id = None
        self.upcoming_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Upcoming only", variable=self.upcoming_var,
                        command=self.refresh).pack(side="left", padx=16)
        ttk.Button(bar, text="Refresh", command=self.refresh).pack(side="right")

        wrap, self.tree = make_tree(self, [
            ("title", "Event", 230, "w"), ("date", "Date", 95, "w"), ("time", "Time", 65, "w"),
            ("venue", "Venue", 150, "w"), ("org", "Organizer", 110, "w"),
            ("seats", "Seats", 70, "center"), ("status", "Status", 90, "center"),
        ], height=9)
        wrap.pack(fill="both", expand=True, padx=28)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # details card
        detail = ttk.Frame(self, style="Card.TFrame", padding=(22, 16))
        detail.pack(fill="x", padx=28, pady=(14, 26))
        self.d_title = ttk.Label(detail, text="Select an event", style="CardTitle.TLabel")
        self.d_title.pack(anchor="w")
        self.d_meta = ttk.Label(detail, text="", style="CardMuted.TLabel")
        self.d_meta.pack(anchor="w", pady=(2, 6))
        self.d_desc = ttk.Label(detail, text="", style="Card.TLabel", justify="left", wraplength=700)
        self.d_desc.pack(anchor="w", fill="x")
        detail.bind("<Configure>", lambda e: self.d_desc.configure(wraplength=max(e.width - 300, 200)))
        buttons = ttk.Frame(detail, style="Card.TFrame")
        buttons.place(relx=1.0, rely=0.5, anchor="e")
        self.reg_btn = ttk.Button(buttons, text="Register", style="Accent.TButton", command=self._register)
        self.reg_btn.pack(side="top", fill="x")
        self.unreg_btn = ttk.Button(buttons, text="Unregister", style="Danger.TButton", command=self._unregister)
        self.unreg_btn.pack(side="top", fill="x", pady=(8, 0))
        self.events: dict[int, dict] = {}
        self._on_select()

    def _debounced_refresh(self, _event=None) -> None:
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(250, self.refresh)

    def refresh(self) -> None:
        keep = selected_id(self.tree)
        ok, events = guard(self, self.db.list_events, search=self.search_var.get(),
                           upcoming_only=self.upcoming_var.get(), for_user_id=self.user.id)
        self.events = {e["id"]: e for e in (events if ok else [])}
        self.tree.delete(*self.tree.get_children())
        for ev in self.events.values():
            status = "Registered" if ev["is_registered"] else event_status(ev)
            tag = "mine" if ev["is_registered"] else {"Past": "past", "Full": "full"}.get(status, "")
            self.tree.insert("", "end", iid=str(ev["id"]), tags=(tag,) if tag else (), values=(
                ev["title"], ev["date"], ev["time"], ev["venue"], ev["organizer_name"],
                f"{ev['registered_count']}/{ev['max_capacity']}", status))
        if keep is not None and str(keep) in self.tree.get_children():
            self.tree.selection_set(str(keep))
        else:
            self._on_select()

    def _on_select(self, _event=None) -> None:
        ev = self.events.get(selected_id(self.tree) or -1)
        if not ev:
            self.d_title.configure(text="Select an event")
            self.d_meta.configure(text="Pick a row above to see the details.")
            self.d_desc.configure(text="")
            self.reg_btn.state(["disabled"])
            self.unreg_btn.state(["disabled"])
            return
        self.d_title.configure(text=ev["title"])
        left = ev["max_capacity"] - ev["registered_count"]
        self.d_meta.configure(
            text=f"{ev['date']} at {ev['time']}   •   {ev['venue']}   •   "
                 f"by {ev['organizer_name']}   •   {max(left, 0)} seat(s) left")
        self.d_desc.configure(text=ev["description"] or "No description provided.")
        status = event_status(ev)
        can_register = (not ev["is_registered"]) and status == "Open"
        self.reg_btn.state(["!disabled"] if can_register else ["disabled"])
        can_leave = ev["is_registered"] and status != "Past"
        self.unreg_btn.state(["!disabled"] if can_leave else ["disabled"])

    def _register(self) -> None:
        event_id = selected_id(self.tree)
        if event_id is None:
            return
        ok, _ = guard(self, self.db.register_for_event, self.user.id, event_id)
        if ok:
            messagebox.showinfo(config.APP_NAME, "You're registered. See you there!", parent=self)
        self.refresh()

    def _unregister(self) -> None:
        event_id = selected_id(self.tree)
        if event_id is None:
            return
        if not messagebox.askyesno(config.APP_NAME, "Cancel your registration for this event?", parent=self):
            return
        guard(self, self.db.unregister_from_event, self.user.id, event_id)
        self.refresh()


class MyRegistrationsPage(Page):
    def build(self) -> None:
        page_header(self, "My Registrations", "Events you have signed up for.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=28, pady=(0, 12))
        self.count_label = ttk.Label(bar, text="", style="Muted.TLabel")
        self.count_label.pack(side="left")
        self.unreg_btn = ttk.Button(bar, text="Unregister", style="Danger.TButton", command=self._unregister)
        self.unreg_btn.pack(side="right")

        wrap, self.tree = make_tree(self, [
            ("title", "Event", 240, "w"), ("date", "Date", 95, "w"), ("time", "Time", 65, "w"),
            ("venue", "Venue", 160, "w"), ("when", "Registered on", 140, "w"), ("status", "Status", 90, "center"),
        ], height=14)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 28))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_button())
        self.tree.bind("<Double-1>", lambda _e: self._unregister())
        self.rows: dict[int, dict] = {}

    def refresh(self) -> None:
        ok, rows = guard(self, self.db.list_user_registrations, self.user.id)
        self.rows = {r["id"]: r for r in (rows if ok else [])}
        self.tree.delete(*self.tree.get_children())
        for ev in self.rows.values():
            status = event_status(ev)
            self.tree.insert("", "end", iid=str(ev["id"]), tags=("past",) if status == "Past" else (), values=(
                ev["title"], ev["date"], ev["time"], ev["venue"], ev["registration_date"],
                "Attended" if status == "Past" else "Upcoming"))
        self.count_label.configure(text=f"{len(self.rows)} registration(s)")
        self._update_button()

    def _update_button(self) -> None:
        ev = self.rows.get(selected_id(self.tree) or -1)
        enabled = ev is not None and event_status(ev) != "Past"
        self.unreg_btn.state(["!disabled"] if enabled else ["disabled"])

    def _unregister(self) -> None:
        event_id = selected_id(self.tree)
        ev = self.rows.get(event_id or -1)
        if not ev or event_status(ev) == "Past":
            return
        if not messagebox.askyesno(config.APP_NAME, f"Cancel your registration for \"{ev['title']}\"?", parent=self):
            return
        guard(self, self.db.unregister_from_event, self.user.id, event_id)
        self.refresh()


# --------------------------------------------------------------------------- #
# Organizer / admin pages
# --------------------------------------------------------------------------- #
class ManageEventsPage(Page):
    def build(self) -> None:
        self.is_admin = self.user.role == config.ROLE_ADMIN
        page_header(
            self, "All Events" if self.is_admin else "My Events",
            "Create, edit and monitor events." if not self.is_admin else "Moderate every event on campus.")

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=28, pady=(0, 12))
        self.search_var = tk.StringVar()
        ttk.Label(bar, text="Search", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        search = ttk.Entry(bar, textvariable=self.search_var, width=26)
        search.pack(side="left")
        search.bind("<KeyRelease>", self._debounced_refresh)
        self._after_id = None

        ttk.Button(bar, text="New Event", style="Accent.TButton", command=self._new).pack(side="right")
        self.attendees_btn = ttk.Button(bar, text="Attendees", command=self._attendees)
        self.attendees_btn.pack(side="right", padx=(0, 8))
        self.delete_btn = ttk.Button(bar, text="Delete", style="Danger.TButton", command=self._delete)
        self.delete_btn.pack(side="right", padx=(0, 8))
        self.edit_btn = ttk.Button(bar, text="Edit", command=self._edit)
        self.edit_btn.pack(side="right", padx=(0, 8))

        columns = [
            ("title", "Event", 230, "w"), ("date", "Date", 95, "w"), ("time", "Time", 65, "w"),
            ("venue", "Venue", 150, "w"), ("org", "Organizer", 110, "w"),
            ("seats", "Seats", 70, "center"), ("status", "Status", 80, "center"),
        ]
        wrap, self.tree = make_tree(self, columns, height=14)
        if not self.is_admin:  # organizers only see their own events
            self.tree.configure(displaycolumns=[c[0] for c in columns if c[0] != "org"])
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 28))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._update_buttons())
        self.tree.bind("<Double-1>", lambda _e: self._edit())
        self.events: dict[int, dict] = {}

    def _debounced_refresh(self, _event=None) -> None:
        if self._after_id:
            self.after_cancel(self._after_id)
        self._after_id = self.after(250, self.refresh)

    def refresh(self, select: int | None = None) -> None:
        keep = select if select is not None else selected_id(self.tree)
        ok, events = guard(self, self.db.list_events, search=self.search_var.get(),
                           organizer_id=None if self.is_admin else self.user.id)
        self.events = {e["id"]: e for e in (events if ok else [])}
        self.tree.delete(*self.tree.get_children())
        for ev in self.events.values():
            status = event_status(ev)
            tag = {"Past": "past", "Full": "full"}.get(status, "")
            self.tree.insert("", "end", iid=str(ev["id"]), tags=(tag,) if tag else (), values=(
                ev["title"], ev["date"], ev["time"], ev["venue"], ev["organizer_name"],
                f"{ev['registered_count']}/{ev['max_capacity']}", status))
        if keep is not None and str(keep) in self.tree.get_children():
            self.tree.selection_set(str(keep))
            self.tree.see(str(keep))
        self._update_buttons()

    def _update_buttons(self) -> None:
        state = ["!disabled"] if selected_id(self.tree) is not None else ["disabled"]
        for btn in (self.edit_btn, self.delete_btn, self.attendees_btn):
            btn.state(state)

    def _selected_event(self) -> dict | None:
        ev = self.events.get(selected_id(self.tree) or -1)
        if ev and not self.is_admin and ev["organizer_id"] != self.user.id:
            messagebox.showerror(config.APP_NAME, "You can only manage your own events.", parent=self)
            return None
        return ev

    def _new(self) -> None:
        data = EventDialog(self, None).show()
        if not data:
            return
        ok, new_id = guard(self, self.db.create_event, organizer_id=self.user.id, **data)
        if ok:
            self.refresh(select=new_id)
            messagebox.showinfo(config.APP_NAME, "Event created.", parent=self)

    def _edit(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        data = EventDialog(self, ev).show()
        if not data:
            return
        ok, _ = guard(self, self.db.update_event, ev["id"], **data)
        if ok:
            self.refresh(select=ev["id"])

    def _delete(self) -> None:
        ev = self._selected_event()
        if not ev:
            return
        extra = ""
        if ev["registered_count"]:
            extra = f"\n\nThis will also remove {ev['registered_count']} registration(s)."
        if not messagebox.askyesno(config.APP_NAME, f"Delete \"{ev['title']}\"?{extra}",
                                   icon="warning", parent=self):
            return
        ok, _ = guard(self, self.db.delete_event, ev["id"])
        if ok:
            self.refresh()

    def _attendees(self) -> None:
        ev = self._selected_event()
        if ev:
            AttendeesDialog(self, ev).show()


class UsersPage(Page):
    def build(self) -> None:
        page_header(self, "Users", "Manage accounts and roles.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=28, pady=(0, 12))
        ttk.Label(bar, text="Set role:", style="Muted.TLabel").pack(side="left")
        self.role_var = tk.StringVar(value=config.ROLE_STUDENT)
        ttk.Combobox(bar, textvariable=self.role_var, values=config.ALL_ROLES,
                     state="readonly", width=14).pack(side="left", padx=8)
        self.apply_btn = ttk.Button(bar, text="Apply", command=self._apply_role)
        self.apply_btn.pack(side="left")
        self.delete_btn = ttk.Button(bar, text="Delete User", style="Danger.TButton", command=self._delete)
        self.delete_btn.pack(side="right")

        wrap, self.tree = make_tree(self, [
            ("id", "ID", 60, "center"), ("username", "Username", 220, "w"),
            ("role", "Role", 110, "w"), ("created", "Joined", 160, "w"),
        ], height=14)
        wrap.pack(fill="both", expand=True, padx=28, pady=(0, 28))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._on_select())
        self.users: dict[int, dict] = {}

    def refresh(self) -> None:
        keep = selected_id(self.tree)
        ok, users = guard(self, self.db.list_users)
        self.users = {u["id"]: u for u in (users if ok else [])}
        self.tree.delete(*self.tree.get_children())
        for u in self.users.values():
            self.tree.insert("", "end", iid=str(u["id"]),
                             values=(u["id"], u["username"], u["role"], u["created_at"]))
        if keep is not None and str(keep) in self.tree.get_children():
            self.tree.selection_set(str(keep))
        self._on_select()

    def _on_select(self) -> None:
        user = self.users.get(selected_id(self.tree) or -1)
        state = ["!disabled"] if user else ["disabled"]
        self.apply_btn.state(state)
        self.delete_btn.state(state)
        if user:
            self.role_var.set(user["role"])

    def _apply_role(self) -> None:
        user = self.users.get(selected_id(self.tree) or -1)
        if not user:
            return
        ok, _ = guard(self, self.db.set_user_role, user["id"], self.role_var.get())
        if ok and user["id"] == self.user.id:
            messagebox.showinfo(config.APP_NAME, "Your own role changed. Please sign in again.", parent=self)
            self.app.show_login()
            return
        self.refresh()

    def _delete(self) -> None:
        user = self.users.get(selected_id(self.tree) or -1)
        if not user:
            return
        if user["id"] == self.user.id:
            messagebox.showerror(config.APP_NAME, "You cannot delete your own account.", parent=self)
            return
        if not messagebox.askyesno(
            config.APP_NAME,
            f"Delete user \"{user['username']}\"?\n\nTheir events and registrations will be removed too.",
            icon="warning", parent=self,
        ):
            return
        ok, _ = guard(self, self.db.delete_user, user["id"])
        if ok:
            self.refresh()


# --------------------------------------------------------------------------- #
# Dashboard shell
# --------------------------------------------------------------------------- #
class Dashboard(ttk.Frame):
    NAV = {
        config.ROLE_STUDENT: [("Overview", OverviewPage), ("Browse Events", BrowseEventsPage),
                              ("My Registrations", MyRegistrationsPage), ("Lab Timetable", LabSchedulePage)],
        config.ROLE_ORGANIZER: [("Overview", OverviewPage), ("My Events", ManageEventsPage),
                                ("Lab Timetable", LabSchedulePage)],
        config.ROLE_TEACHER: [("Overview", OverviewPage), ("Lab Timetable", LabSchedulePage)],
        config.ROLE_ADMIN: [("Overview", OverviewPage), ("All Events", ManageEventsPage),
                            ("Lab Timetable", LabSchedulePage), ("Users", UsersPage)],
    }

    def __init__(self, parent, app: CampusFlowApp, user: User):
        super().__init__(parent)
        self.app = app
        self.user = user
        self.pages: dict[str, Page] = {}
        self.nav_buttons: dict[str, ttk.Button] = {}
        self.current: str | None = None

        sidebar = ttk.Frame(self, style="Sidebar.TFrame", width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ttk.Label(sidebar, text="CampusFlow", style="SidebarBrand.TLabel").pack(anchor="w", padx=22, pady=(28, 22))

        for label, _cls in self.NAV[user.role]:
            btn = ttk.Button(sidebar, text=label, style="Nav.TButton", cursor="hand2",
                             command=lambda l=label: self.show_page(l))
            btn.pack(fill="x", padx=12, pady=2)
            self.nav_buttons[label] = btn

        footer = ttk.Frame(sidebar, style="Sidebar.TFrame")
        footer.pack(side="bottom", fill="x", padx=18, pady=22)
        ttk.Separator(footer).pack(fill="x", pady=(0, 14))
        ttk.Label(footer, text=user.username, style="Sidebar.TLabel",
                  font=(app.font_family, 11, "bold")).pack(anchor="w")
        ttk.Label(footer, text=user.role, style="SidebarMuted.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Button(footer, text="Sign out", style="Ghost.TButton", cursor="hand2",
                   command=self._logout).pack(fill="x")

        self.content = ttk.Frame(self)
        self.content.pack(side="left", fill="both", expand=True)
        self.show_page(self.NAV[user.role][0][0])

    def show_page(self, label: str) -> None:
        if self.current and self.current in self.pages:
            self.pages[self.current].pack_forget()
        if label not in self.pages:
            cls = dict(self.NAV[self.user.role])[label]
            self.pages[label] = cls(self.content, self.app, self.user)
        page = self.pages[label]
        page.pack(fill="both", expand=True)
        page.refresh()
        self.current = label
        for name, btn in self.nav_buttons.items():
            btn.configure(style="NavActive.TButton" if name == label else "Nav.TButton")

    def _logout(self) -> None:
        if messagebox.askyesno(config.APP_NAME, "Sign out of CampusFlow?", parent=self):
            self.app.show_login()


# =========================================================================== #
# Dialogs
# =========================================================================== #
class ModalDialog(tk.Toplevel):
    def __init__(self, parent, title: str):
        super().__init__(parent.winfo_toplevel())
        self.parent = parent
        self.title(title)
        self.configure(bg=P["bg"])
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.result = None
        self.bind("<Escape>", lambda _e: self.destroy())

    def show(self):
        center_on(self, self.parent)
        self.wait_visibility()
        self.grab_set()
        self.focus_set()
        self.wait_window(self)
        return self.result


class LabSessionDialog(ModalDialog):
    def __init__(self, parent, teachers, fixed_teacher_id=None):
        super().__init__(parent, "Schedule Lab Session")
        body = ttk.Frame(self, style="Card.TFrame", padding=24)
        body.pack(fill="both", expand=True, padx=14, pady=14)
        ttk.Label(body, text="Schedule a lab session", style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))
        today = datetime.now().strftime(config.DATE_FMT)
        self.vars = {
            "course_name": tk.StringVar(),
            "session_date": tk.StringVar(value=today),
            "start_time": tk.StringVar(value="10:00"),
            "end_time": tk.StringVar(value="12:00"),
            "room": tk.StringVar(),
            "capacity": tk.StringVar(value="30"),
        }
        self.teacher_map = {t["username"]: t["id"] for t in teachers}
        self.fixed_teacher_id = fixed_teacher_id

        def field(row, col, label, var, width=24):
            ttk.Label(body, text=label, style="Field.TLabel").grid(
                row=row, column=col, sticky="w", pady=(0, 3))
            ttk.Entry(body, textvariable=var, width=width).grid(
                row=row+1, column=col, sticky="ew",
                padx=(0, 12) if col == 0 else 0, pady=(0, 14))

        field(1, 0, "COURSE / LAB NAME", self.vars["course_name"], 28)
        field(1, 1, "ROOM", self.vars["room"], 24)
        field(3, 0, "DATE (YYYY-MM-DD)", self.vars["session_date"])
        field(3, 1, "CAPACITY", self.vars["capacity"])
        field(5, 0, "START (HH:MM)", self.vars["start_time"])
        field(5, 1, "END (HH:MM)", self.vars["end_time"])

        if teachers:
            ttk.Label(body, text="TEACHER", style="Field.TLabel").grid(row=7, column=0, sticky="w", pady=(0, 3))
            self.teacher_var = tk.StringVar(value=next(iter(self.teacher_map)))
            ttk.Combobox(body, textvariable=self.teacher_var, values=list(self.teacher_map),
                         state="readonly", width=25).grid(row=8, column=0, sticky="ew", pady=(0, 16))
        else:
            self.teacher_var = None
            ttk.Label(body, text="TEACHER", style="Field.TLabel").grid(row=7, column=0, sticky="w", pady=(0, 3))
            ttk.Label(body, text="Current teacher", style="Muted.TLabel").grid(row=8, column=0, sticky="w", pady=(0, 16))

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.grid(row=9, column=0, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Schedule", style="Accent.TButton", command=self._save).pack(side="left")
        body.columnconfigure(0, weight=1); body.columnconfigure(1, weight=1)

    def _save(self):
        try:
            date = datetime.strptime(self.vars["session_date"].get().strip(), config.DATE_FMT).strftime(config.DATE_FMT)
            start = datetime.strptime(self.vars["start_time"].get().strip(), config.TIME_FMT).strftime(config.TIME_FMT)
            end = datetime.strptime(self.vars["end_time"].get().strip(), config.TIME_FMT).strftime(config.TIME_FMT)
            capacity = int(self.vars["capacity"].get().strip())
            if not self.vars["course_name"].get().strip() or not self.vars["room"].get().strip():
                raise ValueError("Course/lab name and room are required.")
            if capacity < 1:
                raise ValueError("Capacity must be at least 1.")
            teacher_id = self.fixed_teacher_id or self.teacher_map.get(self.teacher_var.get())
            if not teacher_id:
                raise ValueError("Please choose a teacher.")
            self.result = {
                "course_name": self.vars["course_name"].get().strip(),
                "session_date": date, "start_time": start, "end_time": end,
                "room": self.vars["room"].get().strip(), "capacity": capacity,
                "teacher_id": teacher_id,
            }
        except ValueError as exc:
            messagebox.showwarning(config.APP_NAME, str(exc), parent=self)
            return
        self.destroy()


class EventDialog(ModalDialog):
    """Create (event=None) or edit an event. show() returns the cleaned dict or None."""

    def __init__(self, parent, event: dict | None):
        super().__init__(parent, "Edit Event" if event else "New Event")
        self.event = event
        body = ttk.Frame(self, style="Card.TFrame", padding=28)
        body.pack(fill="both", expand=True, padx=14, pady=14)
        ttk.Label(body, text="Edit event" if event else "Create a new event",
                  style="CardTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))

        today = datetime.now().strftime(config.DATE_FMT)
        self.vars = {
            "title": tk.StringVar(value=event["title"] if event else ""),
            "date": tk.StringVar(value=event["date"] if event else today),
            "time": tk.StringVar(value=event["time"] if event else "10:00"),
            "venue": tk.StringVar(value=event["venue"] if event else ""),
            "capacity": tk.StringVar(value=str(event["max_capacity"]) if event else "50"),
        }

        def field(row, col, label, widget_factory, colspan=1):
            ttk.Label(body, text=label, style="Field.TLabel").grid(
                row=row, column=col, columnspan=colspan, sticky="w", pady=(0, 3))
            widget = widget_factory()
            widget.grid(row=row + 1, column=col, columnspan=colspan, sticky="ew",
                        padx=(0, 12) if col == 0 and colspan == 1 else 0, pady=(0, 14))
            return widget

        self.title_entry = field(1, 0, "TITLE", lambda: ttk.Entry(body, textvariable=self.vars["title"], width=52), 2)
        field(3, 0, "DATE (YYYY-MM-DD)", lambda: ttk.Entry(body, textvariable=self.vars["date"], width=22))
        field(3, 1, "TIME (HH:MM, 24h)", lambda: ttk.Entry(body, textvariable=self.vars["time"], width=22))
        field(5, 0, "VENUE", lambda: ttk.Entry(body, textvariable=self.vars["venue"], width=22))
        field(5, 1, "MAX CAPACITY", lambda: ttk.Entry(body, textvariable=self.vars["capacity"], width=22))

        ttk.Label(body, text="DESCRIPTION", style="Field.TLabel").grid(row=7, column=0, sticky="w", pady=(0, 3))
        self.desc = tk.Text(
            body, width=52, height=5, wrap="word", relief="flat", bg=P["input"], fg=P["text"],
            insertbackground=P["text"], highlightthickness=1, highlightbackground=P["border"],
            highlightcolor=P["accent"], padx=8, pady=7, font=(parent.winfo_toplevel().font_family, 10))
        self.desc.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        if event:
            self.desc.insert("1.0", event["description"])

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.grid(row=9, column=0, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Save changes" if event else "Create event", style="Accent.TButton",
                   command=self._save).pack(side="left")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        self.title_entry.focus_set()

    def _save(self) -> None:
        try:
            data = validators.validate_event_form(
                self.vars["title"].get(), self.desc.get("1.0", "end"), self.vars["date"].get(),
                self.vars["time"].get(), self.vars["venue"].get(), self.vars["capacity"].get(),
                require_future=self.event is None,
            )
        except ValidationError as exc:
            messagebox.showwarning(config.APP_NAME, str(exc), parent=self)
            return
        self.result = data
        self.destroy()


class AttendeesDialog(ModalDialog):
    def __init__(self, parent, event: dict):
        super().__init__(parent, "Attendees")
        self.event = event
        db = parent.winfo_toplevel().db
        body = ttk.Frame(self, style="Card.TFrame", padding=24)
        body.pack(fill="both", expand=True, padx=14, pady=14)
        ttk.Label(body, text=event["title"], style="CardTitle.TLabel").pack(anchor="w")

        ok, attendees = guard(self, db.list_attendees, event["id"])
        self.attendees = attendees if ok else []
        ttk.Label(
            body, style="CardMuted.TLabel",
            text=f"{len(self.attendees)} of {event['max_capacity']} seats filled   •   "
                 f"{event['date']} at {event['time']}   •   {event['venue']}",
        ).pack(anchor="w", pady=(2, 14))

        wrap, tree = make_tree(body, [
            ("n", "#", 40, "center"), ("user", "Username", 200, "w"),
            ("role", "Role", 100, "w"), ("when", "Registered on", 160, "w"),
        ], height=10)
        wrap.pack(fill="both", expand=True)
        for index, row in enumerate(self.attendees, start=1):
            tree.insert("", "end", values=(index, row["username"], row["role"], row["registration_date"]))

        buttons = ttk.Frame(body, style="Card.TFrame")
        buttons.pack(fill="x", pady=(16, 0))
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side="right")
        export = ttk.Button(buttons, text="Export CSV", command=self._export)
        export.pack(side="right", padx=(0, 8))
        if not self.attendees:
            export.state(["disabled"])

    def _export(self) -> None:
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", filetypes=[("CSV file", "*.csv")],
            initialfile=f"attendees_event_{self.event['id']}.csv")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(["Username", "Role", "Registered on"])
                for row in self.attendees:
                    writer.writerow([row["username"], row["role"], row["registration_date"]])
        except OSError as exc:
            messagebox.showerror(config.APP_NAME, f"Could not save the file:\n{exc}", parent=self)
            return
        messagebox.showinfo(config.APP_NAME, "Attendee list exported.", parent=self)

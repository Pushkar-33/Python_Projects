import tkinter as tk
from tkinter import ttk

from ..models import DOMAIN
from ..seed import DEMO_PASSWORD


class LoginFrame(ttk.Frame):
    def __init__(self, master, db, on_success):
        super().__init__(master)
        self.db = db
        self.on_success = on_success
        self.mode = "login"

        self.name_var = tk.StringVar()
        self.user_var = tk.StringVar()
        self.pass_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.error_var = tk.StringVar()

        self.card = ttk.Frame(self, style="Card.TFrame", padding=(36, 30))
        self.card.place(relx=0.5, rely=0.46, anchor="center")
        self._build()

    def _build(self):
        for child in self.card.winfo_children():
            child.destroy()
        register = self.mode == "register"

        ttk.Label(self.card, text="\u2709 SimMail", style="CardBrand.TLabel").pack(anchor="w")
        ttk.Label(self.card, text="Create your account" if register else "Sign in to continue",
                  style="SurfaceMuted.TLabel").pack(anchor="w", pady=(2, 20))

        first = self._field("Full name", self.name_var) if register else None
        username_entry = self._field("Username", self.user_var)
        self._field("Password", self.pass_var, show="\u2022")
        if register:
            self._field("Confirm password", self.confirm_var, show="\u2022")
            ttk.Label(self.card, text=f"Your address will be username@{DOMAIN}",
                      style="SurfaceMuted.TLabel").pack(anchor="w")

        ttk.Label(self.card, textvariable=self.error_var, style="Error.TLabel",
                  wraplength=300).pack(anchor="w", pady=(6, 0))
        ttk.Button(self.card, text="Create account" if register else "Sign in",
                   style="Accent.TButton", command=self._submit).pack(fill="x", pady=(10, 6))
        ttk.Button(self.card,
                   text="Already have an account? Sign in" if register else "New here? Create an account",
                   style="Link.TButton", command=self._toggle).pack()

        if not register and self.db.get_user("tory") is not None:
            ttk.Label(self.card, text=f"Demo accounts: tory / ramy  \u00b7  password: {DEMO_PASSWORD}",
                      style="SurfaceMuted.TLabel").pack(pady=(14, 0))

        (first or username_entry).focus_set()

    def _field(self, label, var, show=""):
        ttk.Label(self.card, text=label, style="Surface.TLabel").pack(anchor="w")
        entry = ttk.Entry(self.card, textvariable=var, width=38, show=show)
        entry.pack(fill="x", pady=(3, 12))
        entry.bind("<Return>", lambda _e: self._submit())
        return entry

    def _toggle(self):
        self.mode = "register" if self.mode == "login" else "login"
        self.error_var.set("")
        self.pass_var.set("")
        self.confirm_var.set("")
        self._build()

    def _submit(self):
        self.error_var.set("")
        username = self.user_var.get().strip().lower()
        password = self.pass_var.get()

        if self.mode == "login":
            if not username or not password:
                self.error_var.set("Enter your username and password.")
                return
            row = self.db.authenticate(username, password)
            if row is None:
                self.error_var.set("Incorrect username or password.")
                return
        else:
            if password != self.confirm_var.get():
                self.error_var.set("Passwords do not match.")
                return
            try:
                row = self.db.create_user(username, self.name_var.get(), password)
            except ValueError as exc:
                self.error_var.set(str(exc))
                return

        self.pass_var.set("")
        self.confirm_var.set("")
        self.on_success(row)

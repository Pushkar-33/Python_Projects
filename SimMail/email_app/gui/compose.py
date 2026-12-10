import tkinter as tk
from tkinter import ttk, messagebox

from ..models import DOMAIN, User, parse_address
from .theme import COLORS, FONTS


class ComposeWindow(tk.Toplevel):
    def __init__(self, master, db, user, on_sent, to="", subject="", body=""):
        super().__init__(master)
        self.db = db
        self.user = user
        self.on_sent = on_sent

        self.title("New Message")
        self.configure(bg=COLORS["surface"])
        self.geometry("620x520")
        self.minsize(440, 380)
        self.transient(master)

        header = tk.Frame(self, bg="#f2f6fc")
        header.pack(fill="x")
        tk.Label(header, text="New Message", bg="#f2f6fc", fg=COLORS["text"],
                 font=FONTS["bold"], padx=16, pady=10).pack(side="left")

        form = ttk.Frame(self, style="Surface.TFrame", padding=(16, 10, 16, 14))
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)

        self.to_var = tk.StringVar(value=to)
        self.subject_var = tk.StringVar(value=subject)
        self.error_var = tk.StringVar()

        ttk.Label(form, text="To", style="SurfaceMuted.TLabel", width=8).grid(row=0, column=0, sticky="w")
        to_entry = ttk.Entry(form, textvariable=self.to_var)
        to_entry.grid(row=0, column=1, sticky="ew", pady=(0, 2))
        ttk.Label(form, text=f"username or username@{DOMAIN} \u00b7 separate several with commas",
                  style="SurfaceMuted.TLabel").grid(row=1, column=1, sticky="w", pady=(0, 8))

        ttk.Label(form, text="Subject", style="SurfaceMuted.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.subject_var).grid(row=2, column=1, sticky="ew", pady=(0, 10))

        body_wrap = ttk.Frame(form, style="Surface.TFrame")
        body_wrap.grid(row=3, column=0, columnspan=2, sticky="nsew")
        form.rowconfigure(3, weight=1)
        self.body = tk.Text(body_wrap, wrap="word", font=FONTS["base"], relief="solid", borderwidth=1,
                            highlightthickness=0, padx=10, pady=10, undo=True,
                            bg=COLORS["surface"], fg=COLORS["text"], insertbackground=COLORS["text"])
        scroll = ttk.Scrollbar(body_wrap, orient="vertical", command=self.body.yview)
        self.body.configure(yscrollcommand=scroll.set)
        self.body.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        if body:
            self.body.insert("1.0", body)
            self.body.mark_set("insert", "1.0")

        actions = ttk.Frame(form, style="Surface.TFrame")
        actions.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(actions, text="Send", style="Accent.TButton", command=self.send).pack(side="left")
        ttk.Label(actions, textvariable=self.error_var, style="Error.TLabel").pack(side="left", padx=12)
        ttk.Button(actions, text="Discard", style="Ghost.TButton", command=self.discard).pack(side="right")

        self.bind("<Control-Return>", lambda _e: self.send())
        self.bind("<Escape>", lambda _e: self.discard())
        self.protocol("WM_DELETE_WINDOW", self.discard)
        (self.body if to else to_entry).focus_set()

    def _body_text(self):
        return self.body.get("1.0", "end-1c")

    def send(self):
        self.error_var.set("")
        addresses = [a.strip() for a in self.to_var.get().replace(";", ",").split(",") if a.strip()]
        if not addresses:
            self.error_var.set("Add at least one recipient.")
            return

        receivers, unknown, seen = [], [], set()
        for address in addresses:
            username = parse_address(address)
            row = self.db.get_user(username) if username else None
            if row is None:
                unknown.append(address)
            elif row["id"] not in seen:
                seen.add(row["id"])
                receivers.append(row)
        if unknown:
            self.error_var.set("No such user: " + ", ".join(unknown))
            return

        subject = self.subject_var.get().strip()
        body = self._body_text()
        if not subject and not body.strip():
            if not messagebox.askyesno("Send empty email?",
                                       "This email has no subject and no text. Send anyway?", parent=self):
                return

        names = []
        for row in receivers:
            receiver = User(row["display_name"], row["username"], row["id"], db=self.db)
            self.user.send_email(receiver, subject, body)
            names.append(receiver.name)

        self.destroy()
        self.on_sent(names)

    def discard(self):
        has_content = self.subject_var.get().strip() or self._body_text().strip()
        if has_content and not messagebox.askyesno("Discard draft?",
                                                   "Discard this message?", parent=self):
            return
        self.destroy()

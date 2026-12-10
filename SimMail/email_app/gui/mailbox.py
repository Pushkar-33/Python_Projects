import datetime
import tkinter as tk
from tkinter import ttk, messagebox

from ..models import InboxError, address_of
from .compose import ComposeWindow
from .theme import COLORS, FONTS


def friendly_date(ts):
    now = datetime.datetime.now()
    if ts.date() == now.date():
        return ts.strftime("%H:%M")
    if ts.year == now.year:
        return ts.strftime("%b %d")
    return ts.strftime("%Y-%m-%d")


class MailboxFrame(ttk.Frame):
    AUTO_REFRESH_MS = 10_000

    def __init__(self, master, db, user, on_logout):
        super().__init__(master)
        self.db = db
        self.user = user
        self.on_logout = on_logout

        self.folder = "inbox"
        self.current_email = None
        self._rows = {}
        self._refresh_job = None
        self._status_job = None
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar()

        self._build_topbar()
        ttk.Label(self, textvariable=self.status_var, style="Muted.TLabel",
                  padding=(16, 4)).pack(side="bottom", fill="x")
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        self._build_content(body)

        self.search_var.trace_add("write", lambda *_: self._populate())
        top = self.winfo_toplevel()
        top.bind("<Control-n>", lambda _e: self.compose())
        top.bind("<F5>", lambda _e: self.refresh())

        self._show_placeholder()
        self.refresh()
        self._schedule_auto_refresh()

    def _build_topbar(self):
        bar = ttk.Frame(self, padding=(16, 10))
        bar.pack(side="top", fill="x")
        ttk.Label(bar, text="\u2709 SimMail", style="Brand.TLabel").pack(side="left")

        ttk.Button(bar, text="Sign out", style="Ghost.TButton", command=self.on_logout).pack(side="right")
        ttk.Label(bar, text=f"{self.user.name}  \u00b7  {address_of(self.user)}",
                  style="Muted.TLabel").pack(side="right", padx=14)

        search = ttk.Frame(bar)
        search.pack(side="left", fill="x", expand=True, padx=(48, 32))
        ttk.Label(search, text="Search", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        entry = ttk.Entry(search, textvariable=self.search_var, style="Search.TEntry")
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Escape>", lambda _e: self.search_var.set(""))

    def _build_sidebar(self, parent):
        side = ttk.Frame(parent, padding=(12, 4, 12, 12))
        side.pack(side="left", fill="y")
        ttk.Button(side, text="\u270e  Compose", style="Compose.TButton",
                   command=self.compose).pack(anchor="w", pady=(0, 16))
        self.nav_inbox = ttk.Button(side, text="Inbox", width=18, style="NavActive.TButton",
                                    command=lambda: self.switch_folder("inbox"))
        self.nav_inbox.pack(fill="x", pady=1)
        self.nav_sent = ttk.Button(side, text="Sent", width=18, style="Nav.TButton",
                                   command=lambda: self.switch_folder("sent"))
        self.nav_sent.pack(fill="x", pady=1)
        ttk.Separator(side).pack(fill="x", pady=10)
        ttk.Button(side, text="\u21bb  Refresh", style="Nav.TButton",
                   command=lambda: self.refresh(announce=True)).pack(fill="x")

    def _build_content(self, parent):
        main = ttk.Frame(parent, padding=(0, 0, 12, 0))
        main.pack(side="left", fill="both", expand=True)
        paned = ttk.PanedWindow(main, orient="horizontal")
        paned.pack(fill="both", expand=True)

        list_card = ttk.Frame(paned, style="Surface.TFrame")
        paned.add(list_card, weight=2)
        header = ttk.Frame(list_card, style="Surface.TFrame", padding=(16, 12, 16, 6))
        header.pack(fill="x")
        self.folder_title = ttk.Label(header, text="Inbox", style="Title.TLabel")
        self.folder_title.pack(side="left")
        self.count_label = ttk.Label(header, style="SurfaceMuted.TLabel")
        self.count_label.pack(side="right")

        tree_wrap = ttk.Frame(list_card, style="Surface.TFrame")
        tree_wrap.pack(fill="both", expand=True, padx=(8, 0))
        self.tree = ttk.Treeview(tree_wrap, columns=("who", "subject", "date"),
                                 show="headings", selectmode="browse")
        self.tree.heading("who", text="From", anchor="w")
        self.tree.heading("subject", text="Subject", anchor="w")
        self.tree.heading("date", text="Date", anchor="e")
        self.tree.column("who", width=140, minwidth=90, anchor="w", stretch=False)
        self.tree.column("subject", width=220, minwidth=120, anchor="w", stretch=True)
        self.tree.column("date", width=80, minwidth=70, anchor="e", stretch=False)
        self.tree.tag_configure("unread", font=FONTS["bold"])
        self.tree.tag_configure("read", foreground=COLORS["read_text"])
        scroll = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Delete>", lambda _e: self.delete_current())

        reader = ttk.Frame(paned, style="Surface.TFrame")
        paned.add(reader, weight=3)
        self.placeholder = ttk.Label(reader, text="Select an email to read",
                                     style="SurfaceMuted.TLabel")
        self.reader = ttk.Frame(reader, style="Surface.TFrame", padding=(24, 16, 24, 16))

        tools = ttk.Frame(self.reader, style="Surface.TFrame")
        tools.pack(fill="x", pady=(0, 12))
        self.reply_btn = ttk.Button(tools, text="\u21a9  Reply", style="Ghost.TButton", command=self.reply)
        self.reply_btn.pack(side="left")
        ttk.Button(tools, text="\u2715  Delete", style="Ghost.TButton",
                   command=self.delete_current).pack(side="left", padx=8)

        self.subject_label = ttk.Label(self.reader, style="Subject.TLabel", wraplength=400)
        self.subject_label.pack(fill="x", anchor="w")
        meta = ttk.Frame(self.reader, style="Surface.TFrame")
        meta.pack(fill="x", pady=(12, 0))
        self.from_label = ttk.Label(meta, style="SurfaceBold.TLabel")
        self.from_label.pack(side="left")
        self.date_label = ttk.Label(meta, style="SurfaceMuted.TLabel")
        self.date_label.pack(side="right")
        self.to_label = ttk.Label(self.reader, style="SurfaceMuted.TLabel")
        self.to_label.pack(anchor="w")
        ttk.Separator(self.reader).pack(fill="x", pady=12)

        body_wrap = ttk.Frame(self.reader, style="Surface.TFrame")
        body_wrap.pack(fill="both", expand=True)
        self.body_text = tk.Text(body_wrap, wrap="word", relief="flat", borderwidth=0,
                                 highlightthickness=0, font=FONTS["base"], bg=COLORS["surface"],
                                 fg=COLORS["text"], spacing3=4, cursor="arrow")
        body_scroll = ttk.Scrollbar(body_wrap, orient="vertical", command=self.body_text.yview)
        self.body_text.configure(yscrollcommand=body_scroll.set, state="disabled")
        self.body_text.pack(side="left", fill="both", expand=True)
        body_scroll.pack(side="right", fill="y")

        self.reader.bind("<Configure>",
                         lambda e: self.subject_label.configure(wraplength=max(e.width - 48, 100)))

    def _box(self):
        return self.user.inbox if self.folder == "inbox" else self.user.sent

    def _show_placeholder(self):
        self.current_email = None
        self.reader.pack_forget()
        self.placeholder.place(relx=0.5, rely=0.45, anchor="center")

    def _show_email(self, email):
        self.placeholder.place_forget()
        self.reader.pack(fill="both", expand=True)
        self.subject_label.configure(text=email.subject or "(no subject)")
        self.from_label.configure(text=f"{email.sender.name}  <{address_of(email.sender)}>")
        self.to_label.configure(text=f"to {email.receiver.name}  <{address_of(email.receiver)}>")
        self.date_label.configure(text=email.timestamp.strftime('%Y-%m-%d %H:%M'))
        self.reply_btn.configure(text="\u21a9  Reply" if self.folder == "inbox" else "\u21aa  Follow up")
        self.body_text.configure(state="normal")
        self.body_text.delete("1.0", "end")
        self.body_text.insert("1.0", email.body)
        self.body_text.configure(state="disabled")

    def set_status(self, message):
        self.status_var.set(message)
        if self._status_job:
            self.after_cancel(self._status_job)
        self._status_job = self.after(6000, lambda: self.status_var.set(""))

    def _populate(self):
        box = self._box()
        query = self.search_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        self._rows.clear()

        shown = 0
        for email in reversed(box.emails):
            if self.folder == "inbox":
                who, tag = email.sender.name, ("read",) if email.read else ("unread",)
            else:
                who, tag = f"To: {email.receiver.name}", ("read",)
            subject = email.subject or "(no subject)"
            if query and query not in f"{who} {subject} {email.body}".lower():
                continue
            iid = str(email.id) if email.id is not None else str(id(email))
            self.tree.insert("", "end", iid=iid, tags=tag,
                             values=(who, subject, friendly_date(email.timestamp)))
            self._rows[iid] = email
            shown += 1

        if self.current_email is not None:
            iid = str(self.current_email.id)
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
        self._update_counts(shown)

    def _update_counts(self, shown=None):
        unread = self.user.inbox.unread_count()
        self.nav_inbox.configure(text=f"Inbox   ({unread})" if unread else "Inbox")
        total = len(self._box().emails)
        if total == 0:
            text = "Your inbox is empty." if self.folder == "inbox" else "No sent emails yet."
        elif shown is not None and shown != total:
            text = f"{shown} of {total} shown"
        else:
            text = f"{total} email{'s' if total != 1 else ''}"
        self.count_label.configure(text=text)

    def switch_folder(self, folder):
        self.folder = folder
        self.nav_inbox.configure(style="NavActive.TButton" if folder == "inbox" else "Nav.TButton")
        self.nav_sent.configure(style="NavActive.TButton" if folder == "sent" else "Nav.TButton")
        self.folder_title.configure(text="Inbox" if folder == "inbox" else "Sent")
        self.tree.heading("who", text="From" if folder == "inbox" else "To")
        self._show_placeholder()
        self._populate()

    def refresh(self, announce=False):
        before = {e.id for e in self.user.inbox.emails}
        selected_id = self.current_email.id if self.current_email else None
        self.user.check_inbox()
        self.user.sent.refresh()
        new = [e for e in self.user.inbox.emails if e.id not in before]

        if selected_id is not None:
            match = next((e for e in self._box().emails if e.id == selected_id), None)
            if match is None:
                self._show_placeholder()
            else:
                self.current_email = match
        self._populate()

        if before and new:
            self.set_status(f"{len(new)} new email{'s' if len(new) != 1 else ''}")
        elif announce:
            self.set_status("Mailbox is up to date.")

    def _schedule_auto_refresh(self):
        self._refresh_job = self.after(self.AUTO_REFRESH_MS, self._auto_refresh)

    def _auto_refresh(self):
        self.refresh()
        self._schedule_auto_refresh()

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        email = self._rows.get(selection[0])
        if email is None or email is self.current_email:
            return
        box = self._box()
        try:
            # Inbox methods use 1-based numbering, as in the console version.
            index = box.emails.index(email) + 1
            if self.folder == "inbox":
                opened = self.user.read_email(index)
            else:
                opened = self.user.sent.read_email(index)
        except (ValueError, InboxError) as exc:
            messagebox.showerror("SimMail", str(exc) or "Email not found.", parent=self)
            return
        self.current_email = opened
        self.tree.item(selection[0], tags=("read",))
        self._show_email(opened)
        self._update_counts()

    def delete_current(self):
        email = self.current_email
        if email is None:
            return
        where = "inbox" if self.folder == "inbox" else "Sent folder"
        subject = email.subject or "(no subject)"
        if not messagebox.askyesno("Delete email", f"Delete \u201c{subject}\u201d from your {where}?",
                                   parent=self):
            return
        box = self._box()
        try:
            index = box.emails.index(email) + 1
            if self.folder == "inbox":
                self.user.delete_email(index)
            else:
                self.user.sent.delete_email(index)
        except (ValueError, InboxError) as exc:
            messagebox.showerror("SimMail", str(exc) or "Email not found.", parent=self)
            return
        self._show_placeholder()
        self._populate()
        self.set_status("Email deleted.")

    def compose(self, to="", subject="", body=""):
        ComposeWindow(self.winfo_toplevel(), self.db, self.user, on_sent=self._after_send,
                      to=to, subject=subject, body=body)

    def reply(self):
        email = self.current_email
        if email is None:
            return
        target = email.sender if self.folder == "inbox" else email.receiver
        subject = email.subject or ""
        if not subject.lower().startswith("re:"):
            subject = f"Re: {subject}".strip()
        quoted = "\n".join(f"> {line}" for line in email.body.splitlines())
        body = (f"\n\nOn {email.timestamp.strftime('%Y-%m-%d %H:%M')}, "
                f"{email.sender.name} wrote:\n{quoted}")
        self.compose(to=address_of(target), subject=subject, body=body)

    def _after_send(self, names):
        self.set_status(f"Email sent from {self.user.name} to {', '.join(names)}!")
        self.refresh()

    def destroy(self):
        for job in (self._refresh_job, self._status_job):
            if job:
                self.after_cancel(job)
        top = self.winfo_toplevel()
        top.unbind("<Control-n>")
        top.unbind("<F5>")
        super().destroy()

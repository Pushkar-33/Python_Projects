import tkinter as tk

from ..models import User
from .login import LoginFrame
from .mailbox import MailboxFrame
from .theme import apply_theme


class SimMailApp(tk.Tk):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.title("SimMail")
        self.geometry("1120x700")
        self.minsize(860, 540)
        apply_theme(self)
        self._frame = None
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_login()

    def _swap(self, frame):
        if self._frame is not None:
            self._frame.destroy()
        self._frame = frame
        frame.pack(fill="both", expand=True)

    def show_login(self):
        self.title("SimMail")
        self._swap(LoginFrame(self, self.db, on_success=self.show_mailbox))

    def show_mailbox(self, row):
        user = User(row["display_name"], row["username"], row["id"], db=self.db)
        self.title(f"SimMail \u2014 {user.name}")
        self._swap(MailboxFrame(self, self.db, user, on_logout=self.show_login))

    def _on_close(self):
        self.db.close()
        self.destroy()

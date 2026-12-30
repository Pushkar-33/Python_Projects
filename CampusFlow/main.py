import logging
import os
import sys
import tkinter as tk
from logging.handlers import RotatingFileHandler
from tkinter import messagebox

import config


def setup_logging() -> None:
    """Log to a file next to the database (a windowed .exe has no console)."""
    try:
        path = os.path.join(config.data_dir(), config.LOG_FILENAME)
        handler = RotatingFileHandler(path, maxBytes=500_000, backupCount=2, encoding="utf-8")
    except OSError:
        handler = logging.StreamHandler()
    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler],
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def enable_high_dpi() -> None:
    """Make text crisp on Windows high-DPI displays (no-op elsewhere)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - purely cosmetic
        pass


def main() -> None:
    setup_logging()
    log = logging.getLogger("campusflow")
    enable_high_dpi()
    try:
        from auth import AuthService
        from database import Database
        from ui_main import CampusFlowApp

        db = Database()
        auth = AuthService(db)
        auth.ensure_default_admin()
        log.info("Starting %s %s (database: %s)", config.APP_NAME, config.APP_VERSION, db.path)
        app = CampusFlowApp(db, auth)
        app.mainloop()
    except Exception as exc:  # startup failure: show something a user can read
        log.exception("Fatal error during startup")
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(config.APP_NAME, f"CampusFlow could not start:\n\n{exc}")
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    main()

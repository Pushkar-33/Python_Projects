"""
config.py - central settings and path helpers for CampusFlow.

The two path helpers below are the key to making the app work BOTH when run
as a normal script AND when frozen into a PyInstaller .exe:

* resource_path()  -> read-only files that ship INSIDE the bundle (icons, seed DB).
                      In a --onefile build these are unpacked to a temp folder
                      (sys._MEIPASS) that is deleted when the app exits.
* get_db_path()    -> the WRITABLE database. It must live OUTSIDE the temp
                      bundle, otherwise every run would start with an empty DB.
"""
import os
import sys

APP_NAME = "CampusFlow"
APP_VERSION = "1.1.0"

# Database: MySQL is the normal demonstration backend. Set DB_BACKEND=sqlite for
# headless/local development without a MySQL server.
DB_BACKEND = os.environ.get("CAMPUSFLOW_DB_BACKEND", "mysql")
MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
MYSQL_USER = os.environ.get("MYSQL_USER", "campusflow")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "campusflow")

def mysql_config(include_database: bool = True) -> dict:
    cfg = {"host": MYSQL_HOST, "port": MYSQL_PORT, "user": MYSQL_USER, "password": MYSQL_PASSWORD}
    if include_database:
        cfg["database"] = MYSQL_DATABASE
    return cfg
DB_FILENAME = "campusflow.db"
LOG_FILENAME = "campusflow.log"

# Optional pre-populated database bundled with the app (see README, "Seed DB").
SEED_DB_RELATIVE = os.path.join("assets", "seed.db")
ICON_RELATIVE = os.path.join("assets", "icon.ico")

# --------------------------------------------------------------------------- #
# Roles
# --------------------------------------------------------------------------- #
ROLE_ADMIN = "Admin"
ROLE_ORGANIZER = "Organizer"
ROLE_STUDENT = "Student"
ROLE_TEACHER = "Teacher"
ALL_ROLES = (ROLE_ADMIN, ROLE_ORGANIZER, ROLE_TEACHER, ROLE_STUDENT)
SIGNUP_ROLES = (ROLE_STUDENT, ROLE_ORGANIZER)  # Staff accounts are created by Admin  # Admins cannot self-register

# First-run administrator account (change the password after first login!)
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"

# --------------------------------------------------------------------------- #
# Validation limits and formats
# --------------------------------------------------------------------------- #
MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_LENGTH = 128
MAX_CAPACITY = 100_000
DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M"
DATETIME_FMT = "%Y-%m-%d %H:%M"

# --------------------------------------------------------------------------- #
# UI settings
# --------------------------------------------------------------------------- #
# Base ttk theme. "clam" is a pure-Tcl theme whose colours can be fully
# restyled, so the dark palette below renders identically on every machine.
# If `ttkthemes` is installed you can try any of its themes instead by setting
# the CAMPUSFLOW_THEME environment variable (e.g. "equilux", "black", "arc").
# Note: image-based ttkthemes (equilux, arc, ...) ignore some palette colours,
# e.g. the purple accent buttons will render grey.
TTK_THEME = os.environ.get("CAMPUSFLOW_THEME", "clam")
FADE_TRANSITIONS = True

PALETTE = {
    "bg": "#1b1d2a",           # main content background
    "surface": "#23263a",      # raised surfaces, inputs hover
    "card": "#2a2e45",         # cards / tables
    "sidebar": "#12131e",      # navigation sidebar
    "input": "#1f2236",        # entry background
    "border": "#3a3f5c",
    "text": "#e8eaf6",
    "muted": "#9aa0c3",
    "accent": "#7c83ff",
    "accent_hover": "#949aff",
    "accent_dark": "#4f56d6",
    "danger": "#e5484d",
    "danger_hover": "#f06368",
    "success": "#4cc38a",
    "warning": "#f5a623",
}


# --------------------------------------------------------------------------- #
# Path helpers
# --------------------------------------------------------------------------- #
def is_frozen() -> bool:
    """True when running from a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> str:
    """Folder that contains the .exe (frozen) or this source file (dev)."""
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(relative: str) -> str:
    """Absolute path to a read-only resource that ships inside the bundle."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def _is_writable_dir(folder: str) -> bool:
    try:
        os.makedirs(folder, exist_ok=True)
        probe = os.path.join(folder, ".cf_write_test")
        with open(probe, "w", encoding="utf-8") as handle:
            handle.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def data_dir() -> str:
    """
    Writable folder for the database and log file.

    Preference order:
      1. CAMPUSFLOW_DATA_DIR environment variable (explicit override)
      2. Next to the .exe / script (portable mode) when that folder is writable
      3. %APPDATA%\\CampusFlow (or ~/.campusflow) when it is not, e.g. the
         .exe was installed under "C:\\Program Files"
    """
    override = os.environ.get("CAMPUSFLOW_DATA_DIR")
    if override and _is_writable_dir(override):
        return override

    portable = app_dir()
    if _is_writable_dir(portable):
        return portable

    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, APP_NAME if os.environ.get("APPDATA") else ".campusflow")
    os.makedirs(folder, exist_ok=True)
    return folder


def get_db_path() -> str:
    """Full path of the SQLite database file."""
    override = os.environ.get("CAMPUSFLOW_DB")
    if override:
        return override
    return os.path.join(data_dir(), DB_FILENAME)

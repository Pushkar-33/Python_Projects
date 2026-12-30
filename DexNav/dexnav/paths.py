"""File-system locations (works both from source and from a PyInstaller .exe)."""
import os
import sys
from pathlib import Path


def base_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)                      # PyInstaller temp dir
    return Path(__file__).resolve().parent.parent


def asset(*parts: str) -> Path:
    return base_dir().joinpath("assets", *parts)


def data_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    p = Path(root) / "DexNav"
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    p = data_dir() / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p

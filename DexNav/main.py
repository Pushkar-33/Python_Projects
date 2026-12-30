"""DexNav entry point."""
from dexnav.app import DexNavApp


def main():
    app = DexNavApp()
    app.mainloop()


if __name__ == "__main__":
    main()

import argparse

from email_app.database import DEFAULT_DB_PATH, Database
from email_app.seed import seed_demo_data


def main():
    parser = argparse.ArgumentParser(description="SimMail - desktop email simulator")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="path to the SQLite database file")
    parser.add_argument("--no-demo", action="store_true", help="skip creating the demo accounts")
    args = parser.parse_args()

    db = Database(args.db)
    if not args.no_demo:
        seed_demo_data(db)

    # Imported lazily so `--help` works on machines without a display.
    from email_app.gui import SimMailApp
    SimMailApp(db).mainloop()


if __name__ == "__main__":
    main()

"""
First-time Windows setup for CampusFlow's local MySQL database.
Run with: python setup_database.py
"""
import getpass, os, re, sys
import mysql.connector

IDENT = re.compile(r"^[A-Za-z0-9_]+$")

def ask(label, default=None, secret=False):
    prompt = f"{label}" + (f" [{default}]" if default else "") + ": "
    value = getpass.getpass(prompt) if secret else input(prompt)
    value = value.strip().replace("\x00", "")
    return value or (default or "")

def ident(value, label):
    if not IDENT.fullmatch(value):
        raise SystemExit(f"{label} may contain only letters, numbers and underscores.")
    return value

def main():
    print("CampusFlow - local MySQL setup")
    print("This creates a local database and a dedicated CampusFlow MySQL account.")
    print()
    admin_user = ask("MySQL administrator username", "root")
    admin_password = getpass.getpass("MySQL administrator password: ")
    db_name = ident(ask("CampusFlow database name", "campusflow"), "Database name")
    app_user = ident(ask("CampusFlow MySQL username", "campusflow"), "Username")
    app_password = app_password = getpass.getpass("CampusFlow MySQL password: ").strip().replace("\x00", "")
    if not app_password:
        raise SystemExit("The CampusFlow MySQL password cannot be empty.")

    try:
        conn = mysql.connector.connect(
            host="127.0.0.1", port=3306, user=admin_user, password=admin_password
        )
    except Exception as exc:
        raise SystemExit(f"Could not connect to MySQL: {exc}")

    cur = conn.cursor()
    qdb = f"`{db_name}`"
    quser = app_user.replace("`", "``")
    try:
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {qdb} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        for host in ("localhost", "127.0.0.1"):
            cur.execute(f"CREATE USER IF NOT EXISTS '{quser}'@'{host}' IDENTIFIED BY %s", (app_password,))
            cur.execute(f"ALTER USER '{quser}'@'{host}' IDENTIFIED BY %s", (app_password,))
            cur.execute(f"GRANT ALL PRIVILEGES ON {qdb}.* TO '{quser}'@'{host}'")
        cur.execute("FLUSH PRIVILEGES")
        conn.commit()
    finally:
        cur.close()
        conn.close()

    # Initialize the actual CampusFlow schema using the application account.
    os.environ.update({
        "CAMPUSFLOW_DB_BACKEND": "mysql",
        "MYSQL_HOST": "127.0.0.1",
        "MYSQL_PORT": "3306",
        "MYSQL_USER": app_user,
        "MYSQL_PASSWORD": app_password,
        "MYSQL_DATABASE": db_name,
    })
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from database import Database
    database = Database()
    if database.count_admins() == 1 and len(database.list_users()) == 1:
        from seed_demo import seed
        seed(database)
        print("Demo users/events/lab sessions were added.")

    with open("campusflow.env", "w", encoding="utf-8") as f:
        for key in ("CAMPUSFLOW_DB_BACKEND","MYSQL_HOST","MYSQL_PORT","MYSQL_USER","MYSQL_PASSWORD","MYSQL_DATABASE"):
            f.write(f"{key}={os.environ[key]}\n")
    print("\nDatabase and schema are ready.")
    print("Configuration saved to campusflow.env.")
    print("Keep campusflow.env private; it contains the local database password.")

if __name__ == "__main__":
    main()

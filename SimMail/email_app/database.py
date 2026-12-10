import hashlib
import hmac
import os
import re
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "simmail.db"

USERNAME_RE = re.compile(r"^[a-z0-9._]{3,20}$")
MIN_PASSWORD_LENGTH = 6
_PBKDF2_ROUNDS = 200_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE,
    display_name  TEXT    NOT NULL,
    password_hash TEXT    NOT NULL,
    salt          TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS emails (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    sender_id           INTEGER NOT NULL REFERENCES users(id),
    receiver_id         INTEGER NOT NULL REFERENCES users(id),
    subject             TEXT    NOT NULL DEFAULT '',
    body                TEXT    NOT NULL DEFAULT '',
    timestamp           TEXT    NOT NULL,
    is_read             INTEGER NOT NULL DEFAULT 0,
    deleted_by_sender   INTEGER NOT NULL DEFAULT 0,
    deleted_by_receiver INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_emails_receiver ON emails(receiver_id, deleted_by_receiver);
CREATE INDEX IF NOT EXISTS idx_emails_sender   ON emails(sender_id, deleted_by_sender);
"""

_EMAIL_SELECT = """
SELECT e.id, e.subject, e.body, e.timestamp, e.is_read,
       s.id AS sender_id,   s.username AS sender_username,   s.display_name AS sender_name,
       r.id AS receiver_id, r.username AS receiver_username, r.display_name AS receiver_name
FROM emails e
JOIN users s ON s.id = e.sender_id
JOIN users r ON r.id = e.receiver_id
"""


def _hash_password(password, salt_hex):
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 bytes.fromhex(salt_hex), _PBKDF2_ROUNDS)
    return digest.hex()


class Database:
    def __init__(self, path=DEFAULT_DB_PATH):
        path = str(path)
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def create_user(self, username, display_name, password):
        username = (username or "").strip().lower()
        display_name = (display_name or "").strip() or username.title()
        if not USERNAME_RE.match(username):
            raise ValueError("Username must be 3-20 characters: letters, numbers, '.' or '_'.")
        if len(password or "") < MIN_PASSWORD_LENGTH:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
        if self.get_user(username) is not None:
            raise ValueError("That username is already taken.")
        salt = os.urandom(16).hex()
        with self.conn:
            self.conn.execute(
                "INSERT INTO users (username, display_name, password_hash, salt) VALUES (?, ?, ?, ?)",
                (username, display_name, _hash_password(password, salt), salt),
            )
        return self.get_user(username)

    def get_user(self, username):
        return self.conn.execute(
            "SELECT * FROM users WHERE username = ?", ((username or "").strip().lower(),)
        ).fetchone()

    def authenticate(self, username, password):
        row = self.get_user(username)
        if row is None:
            return None
        if hmac.compare_digest(row["password_hash"], _hash_password(password, row["salt"])):
            return row
        return None

    def user_count(self):
        return self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def save_email(self, sender_id, receiver_id, subject, body, timestamp):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO emails (sender_id, receiver_id, subject, body, timestamp) "
                "VALUES (?, ?, ?, ?, ?)",
                (sender_id, receiver_id, subject, body, timestamp.isoformat()),
            )
        return cur.lastrowid

    def get_inbox(self, user_id):
        return self.conn.execute(
            _EMAIL_SELECT + " WHERE e.receiver_id = ? AND e.deleted_by_receiver = 0 "
                            "ORDER BY e.timestamp, e.id", (user_id,)
        ).fetchall()

    def get_sent(self, user_id):
        return self.conn.execute(
            _EMAIL_SELECT + " WHERE e.sender_id = ? AND e.deleted_by_sender = 0 "
                            "ORDER BY e.timestamp, e.id", (user_id,)
        ).fetchall()

    def mark_read(self, email_id):
        with self.conn:
            self.conn.execute("UPDATE emails SET is_read = 1 WHERE id = ?", (email_id,))

    def delete_for_receiver(self, email_id):
        self._soft_delete(email_id, "deleted_by_receiver")

    def delete_for_sender(self, email_id):
        self._soft_delete(email_id, "deleted_by_sender")

    def _soft_delete(self, email_id, column):
        # Sender and receiver each hide their own copy; the row is removed once both have.
        with self.conn:
            self.conn.execute(f"UPDATE emails SET {column} = 1 WHERE id = ?", (email_id,))
            self.conn.execute(
                "DELETE FROM emails WHERE id = ? AND deleted_by_sender = 1 AND deleted_by_receiver = 1",
                (email_id,),
            )

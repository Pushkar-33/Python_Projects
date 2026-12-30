"""
database.py - SQLite data-access layer for CampusFlow.

Design notes
------------
* One short-lived connection per operation (`Database.connection()` context
  manager): it commits on success, rolls back on error and ALWAYS closes, so
  the .db file is never left locked - important for a portable desktop app.
* All SQL uses bound parameters (no string formatting of user input) to
  prevent SQL injection.
* PRAGMA foreign_keys is enabled on every connection, so deleting an event or
  user cascades to their registrations.
* Business rules (capacity, duplicate registration, last-admin protection)
  are enforced here, inside transactions, so the UI cannot bypass them.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    from mysql.connector import IntegrityError as MySQLIntegrityError
except ImportError:  # SQLite-only development/tests remain supported
    mysql = None
    mysql_connector = None
    MySQLError = Exception
    MySQLIntegrityError = Exception
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

import config



class _Row(dict):
    """Dictionary-like row that also supports SQLite-style numeric indexing."""
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class _MySQLCursor:
    def __init__(self, cursor):
        self._cursor = cursor
    @property
    def rowcount(self):
        return self._cursor.rowcount
    @property
    def lastrowid(self):
        return self._cursor.lastrowid
    def _row(self, row):
        if row is None:
            return None
        cols = [d[0] for d in self._cursor.description] if self._cursor.description else []
        return _Row(zip(cols, row))
    def fetchone(self):
        return self._row(self._cursor.fetchone())
    def fetchall(self):
        return [self._row(r) for r in self._cursor.fetchall()]


class _MySQLConnection:
    """Small compatibility layer so the existing parameterised SQL works on MySQL."""
    def __init__(self, conn):
        self._conn = conn
    def execute(self, sql, params=()):
        if sql.strip().upper() == "BEGIN IMMEDIATE":
            sql = "START TRANSACTION"
        sql = sql.replace("?", "%s")
        cur = self._conn.cursor()
        try:
            cur.execute(sql, tuple(params))
            return _MySQLCursor(cur)
        except Exception:
            cur.close()
            raise
    def executescript(self, script):
        for statement in script.split(";"):
            statement = statement.strip()
            if statement:
                self.execute(statement)
    def commit(self):
        self._conn.commit()
    def rollback(self):
        self._conn.rollback()
    def close(self):
        self._conn.close()


# --------------------------------------------------------------------------- #
# Exceptions (the UI shows str(exc) directly to the user)
# --------------------------------------------------------------------------- #
class DatabaseError(Exception):
    """Base class for all database / business-rule errors."""


class DuplicateError(DatabaseError):
    """A unique value (e.g. username) already exists."""


class NotFoundError(DatabaseError):
    """The requested record does not exist (any more)."""


class ConflictError(DatabaseError):
    """The action conflicts with a business rule."""


class CapacityError(ConflictError):
    """The event has no seats left."""


# --------------------------------------------------------------------------- #
# Schema
# --------------------------------------------------------------------------- #
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('Admin', 'Student', 'Teacher', 'Organizer')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS events (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    date          TEXT NOT NULL,                       -- YYYY-MM-DD
    time          TEXT NOT NULL,                       -- HH:MM (24h)
    venue         TEXT NOT NULL,
    max_capacity  INTEGER NOT NULL CHECK (max_capacity > 0),
    organizer_id  INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at    TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS registrations (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(id)  ON DELETE CASCADE,
    event_id          INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    registration_date TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (user_id, event_id)
);

CREATE INDEX IF NOT EXISTS idx_events_when     ON events (date, time);
CREATE INDEX IF NOT EXISTS idx_events_org      ON events (organizer_id);
CREATE INDEX IF NOT EXISTS idx_reg_event       ON registrations (event_id);
CREATE INDEX IF NOT EXISTS idx_reg_user        ON registrations (user_id);

CREATE TABLE IF NOT EXISTS lab_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_name TEXT NOT NULL,
    session_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    room TEXT NOT NULL,
    teacher_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_lab_when ON lab_sessions(session_date, start_time, end_time);
"""

MYSQL_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INT PRIMARY KEY AUTO_INCREMENT,
 username VARCHAR(30) NOT NULL UNIQUE,
 password_hash VARCHAR(300) NOT NULL,
 role VARCHAR(20) NOT NULL,
 created_at VARCHAR(32) NOT NULL DEFAULT ''
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS events (
 id INT PRIMARY KEY AUTO_INCREMENT,
 title VARCHAR(100) NOT NULL,
 description VARCHAR(1000) NOT NULL,
 date VARCHAR(10) NOT NULL,
 time VARCHAR(5) NOT NULL,
 venue VARCHAR(100) NOT NULL,
 max_capacity INT NOT NULL,
 organizer_id INT NOT NULL,
 created_at VARCHAR(32) NOT NULL,
 CONSTRAINT fk_events_org FOREIGN KEY (organizer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS registrations (
 id INT PRIMARY KEY AUTO_INCREMENT,
 user_id INT NOT NULL,
 event_id INT NOT NULL,
 registration_date VARCHAR(32) NOT NULL DEFAULT '',
 UNIQUE KEY uq_registration (user_id,event_id),
 CONSTRAINT fk_reg_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
 CONSTRAINT fk_reg_event FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE INDEX IF NOT EXISTS idx_events_when ON events(date,time);
CREATE INDEX IF NOT EXISTS idx_events_org ON events(organizer_id);
CREATE INDEX IF NOT EXISTS idx_reg_event ON registrations(event_id);
CREATE INDEX IF NOT EXISTS idx_reg_user ON registrations(user_id);
CREATE TABLE IF NOT EXISTS lab_sessions (
 id INT PRIMARY KEY AUTO_INCREMENT,
 course_name VARCHAR(100) NOT NULL,
 session_date VARCHAR(10) NOT NULL,
 start_time VARCHAR(5) NOT NULL,
 end_time VARCHAR(5) NOT NULL,
 room VARCHAR(100) NOT NULL,
 teacher_id INT NOT NULL,
 capacity INT NOT NULL,
 created_at VARCHAR(32) NOT NULL,
 CONSTRAINT fk_lab_teacher FOREIGN KEY (teacher_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;
CREATE INDEX IF NOT EXISTS idx_lab_when ON lab_sessions(session_date,start_time,end_time);
"""

_EVENT_SELECT = """
SELECT e.id, e.title, e.description, e.date, e.time, e.venue,
       e.max_capacity, e.organizer_id,
       COALESCE(u.username, 'Unknown') AS organizer_name,
       (SELECT COUNT(*) FROM registrations r WHERE r.event_id = e.id) AS registered_count
       {extra}
FROM events e
LEFT JOIN users u ON u.id = e.organizer_id
"""


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def parse_event_datetime(event: dict) -> datetime:
    """Combine an event's date and time columns into a datetime."""
    return datetime.strptime(f"{event['date']} {event['time']}", config.DATETIME_FMT)


def event_status(event: dict, now: Optional[datetime] = None) -> str:
    """'Past', 'Full' or 'Open' for an event dict from list_events/get_event."""
    now = now or datetime.now()
    if parse_event_datetime(event) < now:
        return "Past"
    if event["registered_count"] >= event["max_capacity"]:
        return "Full"
    return "Open"


def _like_pattern(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _event_row(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["is_registered"] = bool(data.get("is_registered", 0))
    return data


# --------------------------------------------------------------------------- #
# Database class
# --------------------------------------------------------------------------- #
class Database:
    """Thin, dependency-free wrapper around a SQLite file."""

    def __init__(self, path: Optional[str] = None):
        self._use_mysql = path is None and config.DB_BACKEND.lower() == "mysql"
        self.path = path or config.get_db_path()
        if self._use_mysql:
            self._mysql_config = config.mysql_config()
        else:
            folder = os.path.dirname(os.path.abspath(self.path))
            os.makedirs(folder, exist_ok=True)
            self._copy_seed_if_needed()
        self.init_schema()

    # -- infrastructure ----------------------------------------------------- #
    def _copy_seed_if_needed(self) -> None:
        """On first run, copy the optional bundled seed database next to the exe."""
        if os.path.exists(self.path):
            return
        seed = config.resource_path(config.SEED_DB_RELATIVE)
        if os.path.isfile(seed):
            shutil.copyfile(seed, self.path)

    @contextmanager
    def connection(self):
        if self._use_mysql:
            try:
                raw = mysql.connector.connect(**self._mysql_config)
                conn = _MySQLConnection(raw)
            except Exception as exc:
                raise DatabaseError(
                    "Could not connect to MySQL. Check MYSQL_HOST, MYSQL_PORT, MYSQL_USER, "
                    "MYSQL_PASSWORD and MYSQL_DATABASE."
                ) from exc
            try:
                yield conn
                conn.commit()
            except DatabaseError:
                conn.rollback()
                raise
            except Exception as exc:
                conn.rollback()
                if "Duplicate entry" in str(exc):
                    raise DuplicateError("That value is already in use.") from exc
                raise DatabaseError(f"Database error: {exc}") from exc
            finally:
                conn.close()
            return
        try:
            conn = sqlite3.connect(self.path, timeout=10)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open the database: {exc}") from exc
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except DatabaseError:
            conn.rollback()
            raise
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Database error: {exc}") from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connection() as conn:
            conn.executescript(MYSQL_SCHEMA if self._use_mysql else SCHEMA)

    # ======================================================================= #
    # USERS
    # ======================================================================= #
    def create_user(self, username: str, password_hash: str, role: str) -> int:
        with self.connection() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                    (username, password_hash, role),
                )
            except (sqlite3.IntegrityError, MySQLIntegrityError) as exc:
                if "UNIQUE" in str(exc).upper() or "DUPLICATE" in str(exc).upper():
                    raise DuplicateError("That username is already taken.") from exc
                raise DatabaseError(f"Could not create the user: {exc}") from exc
            return cur.lastrowid

    def get_user_by_username(self, username: str) -> Optional[dict]:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
        return dict(row) if row else None

    def get_user(self, user_id: int) -> Optional[dict]:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def list_users(self) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT id, username, role, created_at FROM users ORDER BY username"
            ).fetchall()
        return [dict(r) for r in rows]

    def count_admins(self) -> int:
        with self.connection() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = ?", (config.ROLE_ADMIN,)
            ).fetchone()[0]

    def set_user_role(self, user_id: int, new_role: str) -> None:
        if new_role not in config.ALL_ROLES:
            raise ConflictError("Unknown role.")
        with self.connection() as conn:
            row = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                raise NotFoundError("That user no longer exists.")
            if row["role"] == config.ROLE_ADMIN and new_role != config.ROLE_ADMIN:
                admins = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role = ?", (config.ROLE_ADMIN,)
                ).fetchone()[0]
                if admins <= 1:
                    raise ConflictError("You cannot demote the last remaining Admin.")
            conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))

    def delete_user(self, user_id: int) -> None:
        """Delete a user. Their events and registrations are removed by cascade."""
        with self.connection() as conn:
            row = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
            if not row:
                raise NotFoundError("That user no longer exists.")
            if row["role"] == config.ROLE_ADMIN:
                admins = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role = ?", (config.ROLE_ADMIN,)
                ).fetchone()[0]
                if admins <= 1:
                    raise ConflictError("You cannot delete the last remaining Admin.")
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    # ======================================================================= #
    # EVENTS
    # ======================================================================= #
    def create_event(
        self,
        title: str,
        description: str,
        date: str,
        time: str,
        venue: str,
        max_capacity: int,
        organizer_id: int,
    ) -> int:
        with self.connection() as conn:
            try:
                cur = conn.execute(
                    """INSERT INTO events
                       (title, description, date, time, venue, max_capacity, organizer_id)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (title, description, date, time, venue, max_capacity, organizer_id),
                )
            except sqlite3.IntegrityError as exc:
                raise NotFoundError("The organizer account no longer exists.") from exc
            return cur.lastrowid

    def get_event(self, event_id: int, for_user_id: Optional[int] = None) -> Optional[dict]:
        extra, params = self._registered_flag(for_user_id)
        sql = _EVENT_SELECT.format(extra=extra) + " WHERE e.id = ?"
        with self.connection() as conn:
            row = conn.execute(sql, params + [event_id]).fetchone()
        return _event_row(row) if row else None

    @staticmethod
    def _registered_flag(for_user_id: Optional[int]) -> tuple[str, list]:
        if for_user_id is None:
            return "", []
        extra = (
            ", EXISTS(SELECT 1 FROM registrations r2 "
            "WHERE r2.event_id = e.id AND r2.user_id = ?) AS is_registered"
        )
        return extra, [for_user_id]

    def list_events(
        self,
        search: str = "",
        organizer_id: Optional[int] = None,
        upcoming_only: bool = False,
        for_user_id: Optional[int] = None,
    ) -> list[dict]:
        """
        List events with organizer name and seat counts.
        `for_user_id` adds an `is_registered` flag for that user.
        """
        extra, params = self._registered_flag(for_user_id)
        where: list[str] = []

        if search and search.strip():
            pattern = _like_pattern(search.strip())
            where.append(
                "(e.title LIKE ? ESCAPE '\\' OR e.venue LIKE ? ESCAPE '\\' "
                "OR e.description LIKE ? ESCAPE '\\')"
            )
            params += [pattern, pattern, pattern]
        if organizer_id is not None:
            where.append("e.organizer_id = ?")
            params.append(organizer_id)
        if upcoming_only:
            where.append("(e.date || ' ' || e.time) >= ?")
            params.append(datetime.now().strftime(config.DATETIME_FMT))

        sql = _EVENT_SELECT.format(extra=extra)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY e.date, e.time, e.title"

        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_event_row(r) for r in rows]

    def update_event(
        self,
        event_id: int,
        title: str,
        description: str,
        date: str,
        time: str,
        venue: str,
        max_capacity: int,
    ) -> None:
        with self.connection() as conn:
            registered = conn.execute(
                "SELECT COUNT(*) FROM registrations WHERE event_id = ?", (event_id,)
            ).fetchone()[0]
            if max_capacity < registered:
                raise ConflictError(
                    f"Capacity cannot be lower than the {registered} "
                    f"student(s) already registered."
                )
            cur = conn.execute(
                """UPDATE events
                   SET title = ?, description = ?, date = ?, time = ?,
                       venue = ?, max_capacity = ?
                   WHERE id = ?""",
                (title, description, date, time, venue, max_capacity, event_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("That event no longer exists.")

    def delete_event(self, event_id: int) -> None:
        with self.connection() as conn:
            cur = conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
            if cur.rowcount == 0:
                raise NotFoundError("That event no longer exists.")

    # ======================================================================= #
    # REGISTRATIONS
    # ======================================================================= #
    def register_for_event(self, user_id: int, event_id: int) -> None:
        """
        Register a user for an event.

        BEGIN IMMEDIATE takes the write lock up-front so two people cannot
        grab the last seat at the same time (check + insert is atomic).
        """
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            event = conn.execute(
                "SELECT date, time, max_capacity FROM events WHERE id = ?", (event_id,)
            ).fetchone()
            if not event:
                raise NotFoundError("That event no longer exists.")
            if parse_event_datetime(dict(event)) < datetime.now():
                raise ConflictError("This event has already taken place.")
            if conn.execute(
                "SELECT 1 FROM registrations WHERE user_id = ? AND event_id = ?",
                (user_id, event_id),
            ).fetchone():
                raise ConflictError("You are already registered for this event.")
            taken = conn.execute(
                "SELECT COUNT(*) FROM registrations WHERE event_id = ?", (event_id,)
            ).fetchone()[0]
            if taken >= event["max_capacity"]:
                raise CapacityError("Sorry, this event is full.")
            try:
                conn.execute(
                    "INSERT INTO registrations (user_id, event_id) VALUES (?, ?)",
                    (user_id, event_id),
                )
            except sqlite3.IntegrityError as exc:
                raise NotFoundError("Your account no longer exists.") from exc

    def unregister_from_event(self, user_id: int, event_id: int) -> None:
        with self.connection() as conn:
            cur = conn.execute(
                "DELETE FROM registrations WHERE user_id = ? AND event_id = ?",
                (user_id, event_id),
            )
            if cur.rowcount == 0:
                raise NotFoundError("You are not registered for this event.")

    def is_registered(self, user_id: int, event_id: int) -> bool:
        with self.connection() as conn:
            return (
                conn.execute(
                    "SELECT 1 FROM registrations WHERE user_id = ? AND event_id = ?",
                    (user_id, event_id),
                ).fetchone()
                is not None
            )

    def list_user_registrations(self, user_id: int) -> list[dict]:
        """Events a user registered for, with the registration timestamp."""
        sql = (
            _EVENT_SELECT.format(extra=", r.registration_date AS registration_date")
            + " JOIN registrations r ON r.event_id = e.id AND r.user_id = ?"
            + " ORDER BY e.date, e.time"
        )
        with self.connection() as conn:
            rows = conn.execute(sql, (user_id,)).fetchall()
        return [dict(r) for r in rows]

    def list_attendees(self, event_id: int) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT u.id AS user_id, u.username, u.role, r.registration_date
                   FROM registrations r
                   JOIN users u ON u.id = r.user_id
                   WHERE r.event_id = ?
                   ORDER BY r.registration_date, u.username""",
                (event_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ======================================================================= #
    # LAB / TIMETABLE SESSIONS
    # ======================================================================= #
    def _validate_lab_times(self, start_time: str, end_time: str) -> None:
        try:
            start = datetime.strptime(start_time, config.TIME_FMT)
            end = datetime.strptime(end_time, config.TIME_FMT)
        except ValueError as exc:
            raise ConflictError("Lab times must use HH:MM.") from exc
        if start >= end:
            raise ConflictError("Lab session end time must be after the start time.")

    def list_lab_sessions(self, teacher_id: Optional[int] = None) -> list[dict]:
        sql = """SELECT l.id, l.course_name, l.session_date, l.start_time, l.end_time,
                        l.room, l.teacher_id, u.username AS teacher_name, l.capacity
                 FROM lab_sessions l JOIN users u ON u.id = l.teacher_id"""
        params = []
        if teacher_id is not None:
            sql += " WHERE l.teacher_id = ?"
            params.append(teacher_id)
        sql += " ORDER BY l.session_date, l.start_time, l.room"
        with self.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def create_lab_session(self, course_name: str, session_date: str, start_time: str,
                           end_time: str, room: str, teacher_id: int, capacity: int) -> int:
        course_name, room = (course_name or "").strip(), (room or "").strip()
        if not course_name or not room:
            raise ConflictError("Course name and room are required.")
        self._validate_lab_times(start_time, end_time)
        try:
            datetime.strptime(session_date, config.DATE_FMT)
        except ValueError as exc:
            raise ConflictError("Date must use YYYY-MM-DD.") from exc
        if int(capacity) < 1:
            raise ConflictError("Capacity must be at least 1.")
        with self.connection() as conn:
            # Clash if the same teacher OR same room has an overlapping session.
            clash = conn.execute(
                """SELECT course_name, room, teacher_id FROM lab_sessions
                   WHERE session_date = ?
                     AND (? < end_time AND ? > start_time)
                     AND (teacher_id = ? OR room = ?) LIMIT 1""",
                (session_date, start_time, end_time, teacher_id, room),
            ).fetchone()
            if clash:
                who = "teacher" if clash["teacher_id"] == teacher_id else "room"
                raise ConflictError(
                    f"Timetable clash: this {who} already has an overlapping lab session."
                )
            cur = conn.execute(
                """INSERT INTO lab_sessions
                   (course_name, session_date, start_time, end_time, room, teacher_id, capacity, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (course_name, session_date, start_time, end_time, room, teacher_id, int(capacity),
                 datetime.now().strftime(config.DATETIME_FMT)),
            )
            return cur.lastrowid

    def delete_lab_session(self, session_id: int) -> None:
        with self.connection() as conn:
            cur = conn.execute("DELETE FROM lab_sessions WHERE id = ?", (session_id,))
            if cur.rowcount == 0:
                raise NotFoundError("That lab session no longer exists.")

    def list_teachers(self) -> list[dict]:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT id, username FROM users WHERE role = ? ORDER BY username",
                (config.ROLE_TEACHER,),
            ).fetchall()
        return [dict(r) for r in rows]

    # ======================================================================= #
    # DASHBOARD STATS
    # ======================================================================= #
    def get_stats(self, user_id: int, role: str) -> list[tuple[str, int]]:
        """(label, value) pairs for the dashboard overview cards."""
        now = datetime.now().strftime(config.DATETIME_FMT)
        upcoming = "(CONCAT(e.date, ' ', e.time) >= ?)" if self._use_mysql else "(e.date || ' ' || e.time) >= ?"
        with self.connection() as conn:
            def one(sql: str, *args) -> int:
                return conn.execute(sql, args).fetchone()[0]

            if role == config.ROLE_ADMIN:
                return [
                    ("Users", one("SELECT COUNT(*) FROM users")),
                    ("Events", one("SELECT COUNT(*) FROM events")),
                    ("Upcoming events", one(f"SELECT COUNT(*) FROM events e WHERE {upcoming}", now)),
                    ("Registrations", one("SELECT COUNT(*) FROM registrations")),
                ]
            if role == config.ROLE_ORGANIZER:
                return [
                    ("My events", one("SELECT COUNT(*) FROM events WHERE organizer_id = ?", user_id)),
                    (
                        "My upcoming events",
                        one(
                            f"SELECT COUNT(*) FROM events e WHERE e.organizer_id = ? AND {upcoming}",
                            user_id,
                            now,
                        ),
                    ),
                    (
                        "Total attendees",
                        one(
                            """SELECT COUNT(*) FROM registrations r
                               JOIN events e ON e.id = r.event_id
                               WHERE e.organizer_id = ?""",
                            user_id,
                        ),
                    ),
                ]

            if role == config.ROLE_TEACHER:
                return [
                    ("My lab sessions", one("SELECT COUNT(*) FROM lab_sessions WHERE teacher_id = ?", user_id)),
                    ("Upcoming labs", one("SELECT COUNT(*) FROM lab_sessions WHERE teacher_id = ? AND session_date >= ?", user_id, datetime.now().strftime(config.DATE_FMT))),
                    ("Total lab capacity", one("SELECT COALESCE(SUM(capacity),0) FROM lab_sessions WHERE teacher_id = ?", user_id)),
                ]
            return [
                ("Upcoming events", one(f"SELECT COUNT(*) FROM events e WHERE {upcoming}", now)),
                (
                    "My upcoming registrations",
                    one(
                        f"""SELECT COUNT(*) FROM registrations r
                            JOIN events e ON e.id = r.event_id
                            WHERE r.user_id = ? AND {upcoming}""",
                        user_id,
                        now,
                    ),
                ),
                (
                    "Events attended",
                    one(
                        f"""SELECT COUNT(*) FROM registrations r
                            JOIN events e ON e.id = r.event_id
                            WHERE r.user_id = ? AND {("CONCAT(e.date, ' ', e.time)" if self._use_mysql else "(e.date || ' ' || e.time)")} < ?""",
                        user_id,
                        now,
                    ),
                ),
            ]

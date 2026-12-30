"""
auth.py - password hashing, registration and login.

Passwords are never stored in plain text. We use PBKDF2-HMAC-SHA256 from the
standard library (no extra dependency, nothing extra to bundle in the .exe):

    pbkdf2_sha256$<iterations>$<salt hex>$<hash hex>
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass

import config
from database import Database, DuplicateError
import validators

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 200_000


class AuthError(Exception):
    """Raised for failed logins or rejected registrations."""


@dataclass(frozen=True)
class User:
    """The logged-in user (never contains the password hash)."""

    id: int
    username: str
    role: str


def hash_password(password: str, iterations: int = _ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{_ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, hash_hex = stored.split("$")
        if algorithm != _ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


# Used to keep login timing similar whether or not the username exists.
_DUMMY_HASH = hash_password("campusflow-dummy-password")


class AuthService:
    def __init__(self, db: Database):
        self.db = db

    def ensure_default_admin(self) -> None:
        """Create the first-run admin account if the database has no Admin."""
        if self.db.count_admins() == 0:
            try:
                self.db.create_user(
                    config.DEFAULT_ADMIN_USERNAME,
                    hash_password(config.DEFAULT_ADMIN_PASSWORD),
                    config.ROLE_ADMIN,
                )
            except DuplicateError:
                # A non-admin user already owns the name "admin"; leave it alone.
                pass

    def register(self, username: str, password: str, confirm: str, role: str) -> User:
        username = validators.validate_username(username)
        password = validators.validate_password(password)
        role = validators.validate_signup_role(role)
        if password != confirm:
            raise validators.ValidationError("Passwords do not match.")
        user_id = self.db.create_user(username, hash_password(password), role)
        return User(user_id, username, role)

    def login(self, username: str, password: str) -> User:
        username = (username or "").strip()
        if not username or not password:
            raise AuthError("Please enter your username and password.")
        row = self.db.get_user_by_username(username)
        stored = row["password_hash"] if row else _DUMMY_HASH
        valid = verify_password(password, stored)
        if not row or not valid:
            # Same message for both cases: do not reveal which usernames exist.
            raise AuthError("Invalid username or password.")
        return User(row["id"], row["username"], row["role"])

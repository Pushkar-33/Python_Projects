"""
validators.py - input validation shared by the UI and the service layer.

Every function either returns a cleaned value or raises ValidationError with a
human-friendly message that the UI shows in a messagebox.
"""
import re
from datetime import datetime

import config


class ValidationError(Exception):
    """Raised when user input is invalid."""


_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")


def validate_username(username: str) -> str:
    username = (username or "").strip()
    if not _USERNAME_RE.match(username):
        raise ValidationError(
            "Username must be 3-30 characters and may only contain letters, "
            "numbers, dots, dashes and underscores."
        )
    return username


def validate_password(password: str) -> str:
    password = password or ""
    if len(password) < config.MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password must be at least {config.MIN_PASSWORD_LENGTH} characters long."
        )
    if len(password) > config.MAX_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password must be at most {config.MAX_PASSWORD_LENGTH} characters long."
        )
    return password


def validate_signup_role(role: str) -> str:
    if role not in config.SIGNUP_ROLES:
        raise ValidationError(
            "Please choose a role: " + " or ".join(config.SIGNUP_ROLES) + "."
        )
    return role


def validate_event_form(
    title: str,
    description: str,
    date: str,
    time: str,
    venue: str,
    capacity,
    require_future: bool = False,
) -> dict:
    """Validate and normalise the fields of the event form."""
    title = (title or "").strip()
    description = (description or "").strip()
    venue = (venue or "").strip()

    if not 3 <= len(title) <= 100:
        raise ValidationError("Title must be between 3 and 100 characters.")
    if not venue:
        raise ValidationError("Please enter a venue.")
    if len(venue) > 100:
        raise ValidationError("Venue must be at most 100 characters.")
    if len(description) > 1000:
        raise ValidationError("Description must be at most 1000 characters.")

    try:
        parsed_date = datetime.strptime((date or "").strip(), config.DATE_FMT)
    except ValueError:
        raise ValidationError("Date must use the format YYYY-MM-DD (e.g. 2026-11-05).")
    try:
        parsed_time = datetime.strptime((time or "").strip(), config.TIME_FMT)
    except ValueError:
        raise ValidationError("Time must use the 24-hour format HH:MM (e.g. 14:30).")

    try:
        capacity_int = int(str(capacity).strip())
    except (TypeError, ValueError):
        raise ValidationError("Maximum capacity must be a whole number.")
    if not 1 <= capacity_int <= config.MAX_CAPACITY:
        raise ValidationError(
            f"Maximum capacity must be between 1 and {config.MAX_CAPACITY:,}."
        )

    date_norm = parsed_date.strftime(config.DATE_FMT)
    time_norm = parsed_time.strftime(config.TIME_FMT)

    if require_future:
        when = datetime.strptime(f"{date_norm} {time_norm}", config.DATETIME_FMT)
        if when < datetime.now():
            raise ValidationError("The event must be scheduled in the future.")

    return {
        "title": title,
        "description": description,
        "date": date_norm,
        "time": time_norm,
        "venue": venue,
        "max_capacity": capacity_int,
    }

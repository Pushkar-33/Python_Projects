"""
seed_demo.py - fill the database with demo users and events (optional).

    python seed_demo.py                 # seed the normal database
    python seed_demo.py assets/seed.db  # create a seed DB to bundle in the .exe

Demo logins (password for all: demo123):  organizer1, organizer2, student1..student5
"""
import sys
from datetime import datetime, timedelta

import config
from auth import AuthService, hash_password
from database import Database, DuplicateError

EVENTS = [
    ("Welcome Week Mixer", "Meet new people, grab free snacks and discover student clubs.", 3, "17:00", "Main Quad", 150),
    ("Intro to Machine Learning Workshop", "Hands-on Python session. Bring a laptop.", 5, "14:00", "CS Lab 2", 30),
    ("Inter-College Hackathon", "24 hours of building. Teams of up to four.", 12, "09:00", "Innovation Hub", 80),
    ("Career Fair 2026", "Over 40 companies recruiting for internships and full-time roles.", 18, "10:00", "Sports Complex", 400),
    ("Open Mic Night", "Music, poetry, comedy - sign up on the spot.", 7, "19:30", "Student Cafe", 60),
    ("Photography Walk", "Golden-hour campus walk with the Photo Club.", 9, "16:30", "Library Steps", 20),
]


def seed(db: Database) -> None:
    auth = AuthService(db)
    auth.ensure_default_admin()
    pw = hash_password("demo123")
    ids = {}
    for name, role in [("organizer1", config.ROLE_ORGANIZER), ("organizer2", config.ROLE_ORGANIZER), ("teacher1", config.ROLE_TEACHER)] + [
        (f"student{i}", config.ROLE_STUDENT) for i in range(1, 6)
    ]:
        try:
            ids[name] = db.create_user(name, pw, role)
        except DuplicateError:
            ids[name] = db.get_user_by_username(name)["id"]

    event_ids = []
    for index, (title, desc, days, time, venue, cap) in enumerate(EVENTS):
        date = (datetime.now() + timedelta(days=days)).strftime(config.DATE_FMT)
        owner = ids["organizer1" if index % 2 == 0 else "organizer2"]
        event_ids.append(db.create_event(title, desc, date, time, venue, cap, owner))

    for n in range(1, 6):  # a few registrations so the UI has something to show
        for event_id in event_ids[: n + 1]:
            try:
                db.register_for_event(ids[f"student{n}"], event_id)
            except Exception:  # noqa: BLE001 - demo data only
                pass

    teacher_id = ids["teacher1"]
    labs = [
        ("Database Systems Lab", 4, "10:00", "12:00", "Lab 1", 30),
        ("Python Programming Lab", 6, "13:00", "15:00", "Lab 2", 30),
    ]
    for course, days, start, end, room, cap in labs:
        date = (datetime.now() + timedelta(days=days)).strftime(config.DATE_FMT)
        try:
            db.create_lab_session(course, date, start, end, room, teacher_id, cap)
        except Exception:
            pass


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else None
    database = Database(path)
    seed(database)
    print(f"Demo data written to {database.path}")

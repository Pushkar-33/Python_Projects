"""Headless tests for the database, auth and validation layers (no Tk needed).

Run from the project folder:   python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from auth import AuthError, AuthService, hash_password, verify_password  # noqa: E402
from database import (  # noqa: E402
    CapacityError, ConflictError, Database, DuplicateError, event_status,
)
from validators import ValidationError, validate_event_form  # noqa: E402


def future(days=3):
    return (datetime.now() + timedelta(days=days)).strftime(config.DATE_FMT)


def past(days=3):
    return (datetime.now() - timedelta(days=days)).strftime(config.DATE_FMT)


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(os.path.join(self.tmp.name, "test.db"))
        self.auth = AuthService(self.db)
        self.auth.ensure_default_admin()

    def tearDown(self):
        self.tmp.cleanup()

    # helpers
    def student(self, name):
        return self.auth.register(name, "secret1", "secret1", config.ROLE_STUDENT)

    def organizer(self, name="orga"):
        return self.auth.register(name, "secret1", "secret1", config.ROLE_ORGANIZER)

    def event(self, organizer, capacity=2, date=None, title="Hack Night"):
        return self.db.create_event(title, "desc", date or future(), "18:00", "Hall A", capacity, organizer.id)

    # ---- auth ---------------------------------------------------------- #
    def test_password_hashing(self):
        stored = hash_password("hunter22")
        self.assertNotIn("hunter22", stored)
        self.assertTrue(verify_password("hunter22", stored))
        self.assertFalse(verify_password("wrong", stored))
        self.assertNotEqual(stored, hash_password("hunter22"))  # unique salt

    def test_register_login_and_errors(self):
        self.student("alice")
        user = self.auth.login("ALICE", "secret1")  # usernames are case-insensitive
        self.assertEqual(user.role, config.ROLE_STUDENT)
        with self.assertRaises(AuthError):
            self.auth.login("alice", "nope")
        with self.assertRaises(AuthError):
            self.auth.login("ghost", "secret1")
        with self.assertRaises(DuplicateError):
            self.student("Alice")
        with self.assertRaises(ValidationError):
            self.auth.register("bob", "secret1", "different", config.ROLE_STUDENT)
        with self.assertRaises(ValidationError):
            self.auth.register("bob", "secret1", "secret1", config.ROLE_ADMIN)  # no self-made admins
        with self.assertRaises(ValidationError):
            self.auth.register("b!", "secret1", "secret1", config.ROLE_STUDENT)

    def test_default_admin_login(self):
        user = self.auth.login(config.DEFAULT_ADMIN_USERNAME, config.DEFAULT_ADMIN_PASSWORD)
        self.assertEqual(user.role, config.ROLE_ADMIN)

    def test_sql_injection_attempt_is_harmless(self):
        with self.assertRaises(AuthError):
            self.auth.login("admin' OR '1'='1", "x")

    # ---- events CRUD ---------------------------------------------------- #
    def test_event_crud(self):
        org = self.organizer()
        eid = self.event(org)
        ev = self.db.get_event(eid)
        self.assertEqual(ev["organizer_name"], "orga")
        self.assertEqual(ev["registered_count"], 0)
        self.db.update_event(eid, "New title", "d", future(5), "09:00", "Lab", 10)
        self.assertEqual(self.db.get_event(eid)["title"], "New title")
        self.assertEqual(len(self.db.list_events(search="new")), 1)
        self.assertEqual(len(self.db.list_events(search="100%")), 0)  # wildcard is escaped
        self.db.delete_event(eid)
        self.assertIsNone(self.db.get_event(eid))

    def test_list_filters(self):
        org1, org2 = self.organizer("org1"), self.organizer("org2")
        self.event(org1, title="Future A")
        self.event(org2, title="Future B")
        self.event(org1, date=past(), title="Old")
        self.assertEqual(len(self.db.list_events()), 3)
        self.assertEqual(len(self.db.list_events(upcoming_only=True)), 2)
        self.assertEqual(len(self.db.list_events(organizer_id=org1.id)), 2)

    # ---- registrations --------------------------------------------------- #
    def test_registration_rules(self):
        org = self.organizer()
        a, b, c = self.student("ann1"), self.student("bob1"), self.student("cat1")
        eid = self.event(org, capacity=2)

        self.db.register_for_event(a.id, eid)
        with self.assertRaises(ConflictError):
            self.db.register_for_event(a.id, eid)  # duplicate
        self.db.register_for_event(b.id, eid)
        with self.assertRaises(CapacityError):
            self.db.register_for_event(c.id, eid)  # full

        ev = self.db.get_event(eid, for_user_id=a.id)
        self.assertTrue(ev["is_registered"])
        self.assertEqual(event_status(ev), "Full")
        self.assertEqual([r["username"] for r in self.db.list_attendees(eid)], ["ann1", "bob1"])
        self.assertEqual(len(self.db.list_user_registrations(a.id)), 1)

        self.db.unregister_from_event(a.id, eid)
        self.db.register_for_event(c.id, eid)  # seat freed up

    def test_cannot_register_for_past_event(self):
        org, s = self.organizer(), self.student("stu1")
        eid = self.event(org, date=past())
        with self.assertRaises(ConflictError):
            self.db.register_for_event(s.id, eid)

    def test_capacity_cannot_drop_below_registered(self):
        org, s1, s2 = self.organizer(), self.student("stu1"), self.student("stu2")
        eid = self.event(org, capacity=5)
        self.db.register_for_event(s1.id, eid)
        self.db.register_for_event(s2.id, eid)
        with self.assertRaises(ConflictError):
            self.db.update_event(eid, "t", "d", future(), "10:00", "v", 1)

    def test_cascade_deletes(self):
        org, s = self.organizer(), self.student("stu1")
        eid = self.event(org)
        self.db.register_for_event(s.id, eid)
        self.db.delete_user(org.id)  # removes the organizer's events + registrations
        self.assertIsNone(self.db.get_event(eid))
        self.assertEqual(self.db.list_user_registrations(s.id), [])

    # ---- users ----------------------------------------------------------- #
    def test_last_admin_protected(self):
        admin = self.db.get_user_by_username("admin")
        with self.assertRaises(ConflictError):
            self.db.delete_user(admin["id"])
        with self.assertRaises(ConflictError):
            self.db.set_user_role(admin["id"], config.ROLE_STUDENT)
        s = self.student("stu1")
        self.db.set_user_role(s.id, config.ROLE_ADMIN)
        self.db.set_user_role(admin["id"], config.ROLE_STUDENT)  # fine: another admin exists

    def test_stats(self):
        org, s = self.organizer(), self.student("stu1")
        eid = self.event(org)
        self.db.register_for_event(s.id, eid)
        self.assertEqual(dict(self.db.get_stats(s.id, config.ROLE_STUDENT))["My upcoming registrations"], 1)
        self.assertEqual(dict(self.db.get_stats(org.id, config.ROLE_ORGANIZER))["Total attendees"], 1)
        self.assertEqual(dict(self.db.get_stats(0, config.ROLE_ADMIN))["Registrations"], 1)

    # ---- validators ------------------------------------------------------ #
    def test_event_validation(self):
        ok = validate_event_form("Fest", "", "2030-1-5", "9:30", "Quad", "40", require_future=True)
        self.assertEqual((ok["date"], ok["time"], ok["max_capacity"]), ("2030-01-05", "09:30", 40))
        bad_cases = [
            ("ab", "", "2030-01-05", "10:00", "V", "5"),        # short title
            ("Fest", "", "05/01/2030", "10:00", "V", "5"),      # bad date
            ("Fest", "", "2030-01-05", "25:00", "V", "5"),      # bad time
            ("Fest", "", "2030-01-05", "10:00", "", "5"),       # no venue
            ("Fest", "", "2030-01-05", "10:00", "V", "zero"),   # capacity NaN
            ("Fest", "", "2030-01-05", "10:00", "V", "0"),      # capacity < 1
        ]
        for args in bad_cases:
            with self.assertRaises(ValidationError, msg=str(args)):
                validate_event_form(*args)
        with self.assertRaises(ValidationError):
            validate_event_form("Fest", "", past(), "10:00", "V", "5", require_future=True)


if __name__ == "__main__":
    unittest.main()

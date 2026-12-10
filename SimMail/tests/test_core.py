import unittest

from email_app.database import Database
from email_app.models import InboxError, User, parse_address
from email_app.seed import DEMO_PASSWORD, seed_demo_data


class InMemoryBehaviourTests(unittest.TestCase):
    def setUp(self):
        self.tory = User('Tory')
        self.ramy = User('Ramy')

    def test_send_puts_email_in_receiver_inbox(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi Ramy, just saying hello!')
        lines = self.ramy.check_inbox()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith('1. [Unread] From: Tory | Subject: Hello'))

    def test_read_marks_as_read(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        email = self.ramy.read_email(1)
        self.assertTrue(email.read)
        self.assertIn('[Read]', self.ramy.check_inbox()[0])

    def test_empty_inbox(self):
        with self.assertRaisesRegex(InboxError, 'Inbox is empty.'):
            self.ramy.read_email(1)
        with self.assertRaisesRegex(InboxError, 'Inbox is empty.'):
            self.ramy.delete_email(1)

    def test_invalid_number(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        for bad in (0, 2, -1):
            with self.assertRaisesRegex(InboxError, 'Invalid email number.'):
                self.ramy.read_email(bad)

    def test_delete(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        self.ramy.delete_email(1)
        self.assertEqual(self.ramy.check_inbox(), [])


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        t = self.db.create_user("tory", "Tory", "secret1")
        r = self.db.create_user("ramy", "Ramy", "secret2")
        self.tory = User(t["display_name"], t["username"], t["id"], db=self.db)
        self.ramy = User(r["display_name"], r["username"], r["id"], db=self.db)

    def tearDown(self):
        self.db.close()

    def reload_user(self, user):
        return User(user.name, user.username, user.id, db=self.db)

    def test_emails_are_saved(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi Ramy')
        ramy = self.reload_user(self.ramy)
        ramy.check_inbox()
        self.assertEqual(len(ramy.inbox.emails), 1)
        self.assertEqual(ramy.inbox.emails[0].sender.name, 'Tory')

    def test_read_state_is_saved(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        ramy = self.reload_user(self.ramy)
        ramy.check_inbox()
        ramy.read_email(1)
        again = self.reload_user(self.ramy)
        again.check_inbox()
        self.assertTrue(again.inbox.emails[0].read)

    def test_opening_sent_email_does_not_mark_it_read(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        tory = self.reload_user(self.tory)
        tory.sent.refresh()
        tory.sent.read_email(1)
        ramy = self.reload_user(self.ramy)
        ramy.check_inbox()
        self.assertFalse(ramy.inbox.emails[0].read)

    def test_receiver_delete_keeps_sender_copy(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        ramy = self.reload_user(self.ramy)
        ramy.check_inbox()
        ramy.delete_email(1)
        tory = self.reload_user(self.tory)
        tory.sent.refresh()
        self.assertEqual(len(tory.sent.emails), 1)
        ramy.check_inbox()
        self.assertEqual(ramy.inbox.emails, [])

    def test_row_removed_when_both_delete(self):
        self.tory.send_email(self.ramy, 'Hello', 'Hi')
        ramy, tory = self.reload_user(self.ramy), self.reload_user(self.tory)
        ramy.check_inbox()
        ramy.delete_email(1)
        tory.sent.refresh()
        tory.sent.delete_email(1)
        self.assertEqual(self.db.conn.execute("SELECT COUNT(*) FROM emails").fetchone()[0], 0)

    def test_authentication(self):
        self.assertIsNotNone(self.db.authenticate("TORY", "secret1"))
        self.assertIsNone(self.db.authenticate("tory", "wrong"))
        self.assertIsNone(self.db.authenticate("nobody", "secret1"))

    def test_user_validation(self):
        with self.assertRaises(ValueError):
            self.db.create_user("tory", "Another Tory", "secret1")
        with self.assertRaises(ValueError):
            self.db.create_user("ab", "Too Short", "secret1")
        with self.assertRaises(ValueError):
            self.db.create_user("valid_name", "Weak", "123")

    def test_password_not_stored_in_plain_text(self):
        row = self.db.get_user("tory")
        self.assertNotIn("secret1", row["password_hash"])


class SeedAndAddressTests(unittest.TestCase):
    def test_seed_runs_once(self):
        db = Database(":memory:")
        self.assertTrue(seed_demo_data(db))
        self.assertFalse(seed_demo_data(db))
        self.assertIsNotNone(db.authenticate("ramy", DEMO_PASSWORD))
        self.assertEqual(len(db.get_inbox(db.get_user("ramy")["id"])), 1)
        db.close()

    def test_parse_address(self):
        self.assertEqual(parse_address("Ramy"), "ramy")
        self.assertEqual(parse_address("ramy@simmail.local"), "ramy")
        self.assertEqual(parse_address("Ramy <ramy@simmail.local>"), "ramy")
        self.assertIsNone(parse_address("ramy@gmail.com"))


if __name__ == "__main__":
    unittest.main()

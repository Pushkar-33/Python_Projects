import datetime

DOMAIN = "simmail.local"


class InboxError(Exception):
    pass


def address_of(user):
    return f"{user.username}@{DOMAIN}"


def parse_address(text):
    # Accepts "ramy", "ramy@simmail.local" or "Ramy <ramy@simmail.local>".
    # Returns None for addresses outside the simulator's domain.
    text = text.strip().lower()
    if "<" in text and text.endswith(">"):
        text = text[text.index("<") + 1:-1].strip()
    if "@" in text:
        local, _, domain = text.partition("@")
        return local if domain == DOMAIN else None
    return text or None


class Email:
    def __init__(self, sender, receiver, subject, body,
                 timestamp=None, read=False, email_id=None):
        self.id = email_id
        self.sender = sender
        self.receiver = receiver
        self.subject = subject
        self.body = body
        self.timestamp = timestamp or datetime.datetime.now()
        self.read = read

    def mark_as_read(self):
        self.read = True

    def format_full_email(self):
        return (
            "\n--- Email ---\n"
            f"From: {self.sender.name}\n"
            f"To: {self.receiver.name}\n"
            f"Subject: {self.subject}\n"
            f"Received: {self.timestamp.strftime('%Y-%m-%d %H:%M')}\n"
            f"Body: {self.body}\n"
            "------------\n"
        )

    def display_full_email(self):
        self.mark_as_read()
        print(self.format_full_email())

    def __str__(self):
        status = 'Read' if self.read else 'Unread'
        return (f"[{status}] From: {self.sender.name} | Subject: {self.subject} | "
                f"Time: {self.timestamp.strftime('%Y-%m-%d %H:%M')}")


class User:
    def __init__(self, name, username=None, user_id=None, db=None):
        self.name = name
        self.username = username or name.lower()
        self.id = user_id
        self.db = db
        self.inbox = Inbox(owner=self, db=db)
        self.sent = SentFolder(owner=self, db=db)

    def send_email(self, receiver, subject, body):
        email = Email(sender=self, receiver=receiver, subject=subject, body=body)
        if self.db is not None:
            email.id = self.db.save_email(self.id, receiver.id, subject, body, email.timestamp)
        receiver.inbox.receive_email(email)
        self.sent.receive_email(email)
        return email

    def check_inbox(self):
        self.inbox.refresh()
        return self.inbox.list_emails()

    def read_email(self, index):
        return self.inbox.read_email(index)

    def delete_email(self, index):
        return self.inbox.delete_email(index)


class Inbox:
    def __init__(self, owner=None, db=None):
        self.owner = owner
        self.db = db
        self.emails = []

    def receive_email(self, email):
        self.emails.append(email)

    def list_emails(self):
        return [f'{i}. {email}' for i, email in enumerate(self.emails, start=1)]

    def read_email(self, index):
        actual_index = self._validate(index)
        email = self.emails[actual_index]
        self._on_open(email)
        return email

    def delete_email(self, index):
        actual_index = self._validate(index)
        email = self.emails[actual_index]
        del self.emails[actual_index]
        self._on_delete(email)
        return email

    def _validate(self, index):
        if not self.emails:
            raise InboxError('Inbox is empty.')
        actual_index = index - 1
        if actual_index < 0 or actual_index >= len(self.emails):
            raise InboxError('Invalid email number.')
        return actual_index

    def unread_count(self):
        return sum(1 for email in self.emails if not email.read)

    def refresh(self):
        if self.db is None or self.owner is None or self.owner.id is None:
            return
        self.emails = [self._row_to_email(row) for row in self._fetch_rows()]

    def _fetch_rows(self):
        return self.db.get_inbox(self.owner.id)

    def _on_open(self, email):
        email.mark_as_read()
        if self.db is not None and email.id is not None:
            self.db.mark_read(email.id)

    def _on_delete(self, email):
        if self.db is not None and email.id is not None:
            self.db.delete_for_receiver(email.id)

    @staticmethod
    def _row_to_email(row):
        sender = User(row["sender_name"], row["sender_username"], row["sender_id"])
        receiver = User(row["receiver_name"], row["receiver_username"], row["receiver_id"])
        return Email(
            sender, receiver, row["subject"], row["body"],
            timestamp=datetime.datetime.fromisoformat(row["timestamp"]),
            read=bool(row["is_read"]),
            email_id=row["id"],
        )


class SentFolder(Inbox):
    def _fetch_rows(self):
        return self.db.get_sent(self.owner.id)

    def _on_open(self, email):
        # Viewing a sent email must not mark it as read for the receiver.
        pass

    def _on_delete(self, email):
        if self.db is not None and email.id is not None:
            self.db.delete_for_sender(email.id)

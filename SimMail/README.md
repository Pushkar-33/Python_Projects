# SimMail

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![GUI](https://img.shields.io/badge/GUI-tkinter-informational)
![Database](https://img.shields.io/badge/database-SQLite-lightgrey)
![License](https://img.shields.io/badge/license-MIT-green)

A desktop email client simulator built with Python, tkinter and SQLite. Users can
create accounts, send and receive messages, reply, search and manage their mailbox
through a familiar email-client interface. All data is stored locally.

The project started as a console program ([`legacy/Email_Simulator.py`](legacy/Email_Simulator.py))
and was extended into a full desktop application while keeping its original core design.

## Features

- Account registration and sign-in with salted PBKDF2-SHA256 password hashing
- Inbox with unread highlighting and an unread counter
- Sent folder
- Compose to one or more recipients, with reply and quoted text
- Delete per mailbox: sender and receiver each keep their copy until both delete it
- Live search across sender, subject and body
- Resizable reading pane
- Persistent storage in SQLite
- Automatic refresh every 10 seconds
- Keyboard shortcuts: `Ctrl+N` compose, `Ctrl+Enter` send, `Delete` delete, `F5` refresh

## Requirements

- Python 3.8 or newer
- No third-party packages. On some Linux distributions tkinter is installed separately:
  `sudo apt install python3-tk`

## Getting Started

```bash
git clone https://github.com/Pushkar-33/Python_Projects.git
cd SimMail
python main.py
```

On first launch the app creates `data/simmail.db` with two demo accounts:

| Username | Password      |
| -------- | ------------- |
| `tory`   | `password123` |
| `ramy`   | `password123` |

To see messages arrive in real time, open two instances of the app and sign in as a different user in each.

### Command-line options

| Command                             | Description                              |
| ----------------------------------- | ---------------------------------------- |
| `python main.py --db path.db`       | Use a different database file            |
| `python main.py --no-demo`          | Start without creating the demo accounts |
| `python console_demo.py`            | Run the original console scenario        |
| `python -m unittest discover tests` | Run the test suite                       |

## Project Structure

```
SimMail/
├── main.py                  Application entry point
├── console_demo.py          Original console scenario
├── email_app/
│   ├── models.py            Email, User, Inbox and SentFolder
│   ├── database.py          SQLite persistence and authentication
│   ├── seed.py              Demo accounts
│   └── gui/
│       ├── app.py           Main window and screen switching
│       ├── login.py         Sign-in and registration
│       ├── mailbox.py       Sidebar, message list and reading pane
│       ├── compose.py       New message window
│       └── theme.py         Colours, fonts and ttk styles
├── tests/
│   └── test_core.py         Unit tests for models and database
└── legacy/
    └── Email_Simulator.py   Original console version
```

## Design

The core logic lives in `email_app/models.py` and is independent of the interface:

- `User.send_email` creates an `Email` and delivers it to the receiver's `Inbox`.
- `Inbox` stores emails in arrival order and addresses them with 1-based numbers.
- Reading an email marks it as read; invalid requests raise `InboxError`
  (`Inbox is empty.` / `Invalid email number.`).

These classes work fully in memory, as in the original console program, or with a
`Database` attached, in which case every send, read and delete is persisted.
The tkinter interface and the console demo are both thin layers on top of the same classes.

## Testing

The test suite covers the core logic, persistence and authentication and needs no display:

```bash
python -m unittest discover tests -v
```

Tests also run automatically on GitHub Actions for every push and pull request.

## License

Released under the [MIT License](LICENSE).

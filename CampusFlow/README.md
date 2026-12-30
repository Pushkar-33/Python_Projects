# CampusFlow

A desktop campus event and lab-scheduling management application built with **Python, Tkinter, and MySQL**. CampusFlow brings event discovery, registration, event administration, and lab timetable management into one role-based application.

> **Project status:** CampusFlow is a local desktop/classroom project. The MySQL setup and Windows GUI workflow should be tested on the target Windows machine before relying on it in a live environment.

## Features

### Role-based access

CampusFlow supports four roles:

- **Admin** — manage users and roles, oversee campus events, and access the lab timetable.
- **Organizer** — create, edit, and manage events, and view attendee information.
- **Teacher** — view and schedule lab sessions.
- **Student** — browse events, register or unregister, and view personal registrations.

### Event management

- Create, edit, search, and delete events.
- View event details, dates, times, venues, and capacity.
- Register for events and cancel registrations.
- View event attendees and personal registrations.

### Lab timetable

- Schedule practical/lab sessions with a teacher, room, date, and time range.
- Detect overlapping sessions that create teacher or room scheduling conflicts.
- View the lab timetable according to the signed-in role.

### Other project features

- Password hashing using PBKDF2-HMAC-SHA256.
- MySQL database support for the normal Windows demo setup.
- SQLite compatibility for local development and backend tests.
- Windows setup and launch scripts.
- Optional Windows executable build using PyInstaller.

## Tech stack

| Area | Technology |
|---|---|
| Language | Python |
| Desktop UI | Tkinter / ttk |
| UI themes | ttkthemes |
| Database | MySQL, with SQLite support for tests/development |
| MySQL driver | MySQL Connector/Python |
| Testing | Python `unittest` |
| Packaging | PyInstaller |

## Screenshots

Add screenshots of the application here after capturing them from your running build. For example:

```md
![CampusFlow dashboard](docs/images/dashboard.png)
```

## Requirements

For the included Windows setup workflow, install:

1. **Windows 10/11**
2. **Python 3.10 or newer**, available on PATH
3. **MySQL Server 8.x**, running locally

The application is designed to connect to a local MySQL instance by default. The standard connection is `127.0.0.1:3306`.

## Installation and setup (Windows)

1. Clone the repository:

   ```bash
   git clone https://github.com/YOUR_USERNAME/CampusFlow.git
   cd CampusFlow
   ```

2. Make sure MySQL Server is installed and running.
3. Double-click `setup.bat`, or run it from Command Prompt:

   ```bat
   setup.bat
   ```

   The setup script creates a virtual environment, installs Python dependencies, and starts the MySQL configuration helper. You will be asked for your MySQL administrator credentials and a password for the CampusFlow database account. The helper creates the database, application account, and tables, then writes the local settings to `campusflow.env`.

4. Start the application:

   ```bat
   run.bat
   ```

   `run.bat` loads the local settings from `campusflow.env` and launches the application.

## Running manually

After creating and activating a virtual environment, install dependencies:

```bash
python -m venv .venv
```

On Windows Command Prompt:

```bat
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

The default configuration uses MySQL. Configure the environment variables below before starting the app if you are not using the setup script.

## Configuration

The application reads its database configuration from environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `CAMPUSFLOW_DB_BACKEND` | Database backend | `mysql` |
| `MYSQL_HOST` | MySQL server host | `127.0.0.1` |
| `MYSQL_PORT` | MySQL server port | `3306` |
| `MYSQL_USER` | MySQL application username | `campusflow` |
| `MYSQL_PASSWORD` | MySQL application password | Empty unless configured |
| `MYSQL_DATABASE` | Database name | `campusflow` |

A sample configuration is provided in `.env.example`. Do not commit `campusflow.env` or any file containing real credentials. Keep database passwords private and use a strong password for your local MySQL account.

For SQLite development/testing, set:

```bat
set CAMPUSFLOW_DB_BACKEND=sqlite
```

The SQLite database path can optionally be overridden with `CAMPUSFLOW_DB`.

## Demo accounts

The setup process seeds demonstration users when it initializes a fresh database. The current demo credentials are:

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Teacher | `teacher1` | `demo123` |
| Organizer | `organizer1` | `demo123` |
| Student | `student1` | `demo123` |

**Security note:** These are demo credentials, not production credentials. Change the default administrator password and remove or change demo accounts before using the application with real users or data.

## Running tests

Run the backend unit tests with:

```bash
python -m unittest discover -s tests -v
```

The tests use the SQLite-compatible backend and do not replace a real MySQL integration test. A live MySQL connection and the Windows GUI should be tested separately on the target machine.

## Building a Windows executable

The repository includes `build.bat`. On Windows, run:

```bat
build.bat
```

The script installs the requirements, runs the unit tests, and uses PyInstaller to create a windowed executable at:

```text
dist/CampusFlow.exe
```

## Project structure

```text
CampusFlow/
├── .github/workflows/   # GitHub Actions workflow
├── tests/               # Backend unit tests
├── auth.py              # Authentication and password hashing
├── config.py            # Application and database configuration
├── database.py          # Database operations
├── main.py              # Application entry point
├── ui_main.py           # Tkinter interface and application pages
├── validators.py        # Input validation
├── schema.sql           # MySQL database schema
├── seed_demo.py         # Demo data creation
├── setup_database.py    # Local MySQL setup helper
├── requirements.txt     # Python dependencies
├── setup.bat            # First-time Windows setup
├── run.bat              # Launch the application
└── build.bat            # Build the Windows executable
```

## Limitations and notes

- CampusFlow is currently a local desktop application; it is not a hosted web application.
- The included Windows setup expects a local MySQL Server installation.
- Demo credentials are intended only for demonstration.
- The included automated backend tests do not prove that every MySQL or Windows GUI workflow works on every machine.

## Contributing

Suggestions, bug reports, and improvements are welcome. If you plan to make a change, consider opening an issue first to discuss the proposed update.

## License

This project is licensed under the MIT License. See the [`LICENSE`](LICENSE) file for details.

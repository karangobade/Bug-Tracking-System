# Bug Tracking System

A full-featured Flask web application for tracking software bugs, with user
authentication and a live dashboard. Built with Flask, Flask-SQLAlchemy, and
SQLite.

## Features

- **User Authentication** — Register / Login / Logout with hashed passwords
  (Werkzeug `generate_password_hash`)
- **Bug CRUD** — Create, view, edit, and delete bug reports
- **Status Tracking** — Open → In Progress → Resolved → Closed
- **Priority Levels** — Low / Medium / High / Critical
- **Dashboard** — Live counts by status, filterable bug list by status and priority
- **Quick Status Update** — Change a bug's status directly from its detail page
- **Session-protected routes** — Dashboard and bug routes require login

## Project Structure

```
bug_tracker/
├── app.py                  # Flask app: models, routes, auth
├── requirements.txt
└── templates/
    ├── base.html            # Shared layout, navbar, styling
    ├── login.html
    ├── register.html
    ├── dashboard.html        # Stats + filterable bug table
    ├── bug_form.html         # Create / edit bug
    └── bug_detail.html       # Single bug view + quick status update
```

## Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py
```

The app will be available at `http://127.0.0.1:5000`. The SQLite database
(`bugtracker.db`) is created automatically on first run.

## Usage

1. Register a new account at `/register`
2. Log in at `/login`
3. From the dashboard, click **+ New Bug** to report an issue
4. Use the filters on the dashboard to narrow by status or priority
5. Click a bug title to view details, update its status, edit, or delete it

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite via Flask-SQLAlchemy (ORM)
- **Auth:** Flask sessions + Werkzeug password hashing
- **Frontend:** Jinja2 templates, vanilla CSS (no external frameworks)

## Notes

- Change `app.config['SECRET_KEY']` before deploying anywhere public.
- This uses Flask's built-in dev server — for production, run behind
  Gunicorn/Waitress with `debug=False`.

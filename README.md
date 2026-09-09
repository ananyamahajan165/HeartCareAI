# HeartCare AI — Authentication Module

Intelligent Heart Disease Prediction & Clinical Decision Support System
**Final Year B.E. AIML Project — Authentication (Login & Signup) Module**

A premium, AI-and-healthcare-themed desktop authentication experience built
entirely in Python with CustomTkinter, SQLite and bcrypt.

## Features

- Animated splash screen with a pulsing heartbeat logo
- Glassmorphism-inspired, rounded, gradient-tinted UI (light theme only)
- Animated background: floating AI particles, a neural-network node graph,
  a DNA helix outline, faint medical crosses, glowing orbs and a slowly
  moving ECG heartbeat waveform
- Login page: email/password with validation, show/hide password,
  Remember Me (persists only the e-mail, never the password), Forgot
  Password (placeholder), a loading spinner during authentication,
  toast notifications, and a shake animation on invalid input
- Signup page: full name, email, phone, age, gender, password + confirm
  password, live password-strength meter with a requirements checklist
  (8+ chars, uppercase, lowercase, number, special character), terms
  acceptance, duplicate-email detection, and full field-level validation
- Passwords are always hashed with **bcrypt** before being stored in SQLite
- Login never reveals whether an e-mail is registered — an unknown e-mail
  and a wrong password both return the same generic error
- Temporary Patient Dashboard shown after login, with a working Logout
  that clears the session
- Clean OOP architecture — UI, database, validation and animation logic
  are fully separated into their own modules

## Project Structure

```
HeartCareAI/
├── assets/            # (reserved for icons/images)
├── database/
│   └── db_manager.py   # SQLite + bcrypt persistence layer
├── dashboard/
│   └── patient_dashboard.py  # Temporary post-login placeholder screen
├── ui/
│   ├── app.py            # Main window, splash screen, frame routing
│   ├── login_page.py     # Login screen
│   └── signup_page.py    # Signup screen
├── components/
│   ├── background.py     # Animated AI/healthcare canvas background
│   └── custom_widgets.py # Glow inputs, buttons, logo, toasts, strength bar
├── utils/
│   ├── theme.py           # Colours, fonts, spacing tokens
│   ├── validators.py      # Email/phone/age/password validation
│   └── session.py         # "Remember Me" e-mail persistence helper
├── animations/
│   └── animator.py       # Fade, slide, shake, pulse & spinner helpers
├── main.py                # Entry point
└── requirements.txt
```

## Setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
python main.py
```

The SQLite database (`database/heartcare.db`) and the `users` table are
created automatically on first run. If it already exists from an older
version of this project, it's migrated automatically to add the
`last_login` column.

## Database Schema

| Column        | Type    |
|---------------|---------|
| id            | INTEGER PRIMARY KEY |
| full_name     | TEXT    |
| email         | TEXT (UNIQUE) |
| phone         | TEXT    |
| age            | INTEGER |
| gender        | TEXT    |
| password_hash | TEXT (bcrypt) |
| created_at    | TEXT    |
| last_login    | TEXT (nullable) |

## Notes

- This deliverable implements **only** the Authentication Module as
  requested. `app.py`'s `_on_login_success` / `_show_dashboard` hand-off
  point is where the rest of the HeartCare AI system (the ML prediction
  UI) will be plugged in, replacing `dashboard/patient_dashboard.py`.
- If the SQLite database can't be opened (e.g. permissions issue), the
  app shows a friendly "Database Unavailable" screen with a Retry button
  instead of crashing.
- Tested end-to-end under a headless X server: signup → duplicate-email
  rejection → weak-password rejection → wrong-password rejection →
  successful login → dashboard → logout → Remember Me persistence, on
  Python 3.12.

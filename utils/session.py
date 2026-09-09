"""
session.py
----------
Lightweight local "Remember Me" helper for the Login page.

Only ever stores the user's e-mail address in a small local JSON file
so the Login page can be pre-filled the next time the app is opened.
It never stores the password (plain-text or hashed) — this is purely a
convenience feature, not a login/auth token or "keep me signed in"
session. The user still has to enter their password to log in.
"""

import json
import os

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SESSION_FILE = os.path.join(_BASE_DIR, "database", "remember_me.json")


def remember_email(email: str) -> None:
    """Persist the given e-mail so it's pre-filled on next launch."""
    try:
        os.makedirs(os.path.dirname(_SESSION_FILE), exist_ok=True)
        with open(_SESSION_FILE, "w", encoding="utf-8") as f:
            json.dump({"email": email.strip().lower()}, f)
    except OSError:
        pass  # Remember-me is a convenience feature; never let it crash the app.


def forget_email() -> None:
    """Remove any previously remembered e-mail."""
    try:
        if os.path.exists(_SESSION_FILE):
            os.remove(_SESSION_FILE)
    except OSError:
        pass


def get_remembered_email():
    """Return the previously remembered e-mail, or None if there isn't one."""
    try:
        if os.path.exists(_SESSION_FILE):
            with open(_SESSION_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("email") or None
    except (OSError, ValueError):
        pass
    return None

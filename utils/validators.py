"""
validators.py
--------------
Pure validation logic for the Authentication module.
Kept free of any UI code so it can be unit-tested independently.
"""

import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")  # 10-digit mobile number


def validate_email(email: str) -> bool:
    """Return True if the e-mail address is syntactically valid."""
    if not email:
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def validate_phone(phone: str) -> bool:
    """Return True for a valid 10-digit phone number."""
    if not phone:
        return False
    return bool(PHONE_REGEX.match(phone.strip()))


def validate_age(age: str):
    """Return (is_valid, message)."""
    if not age or not str(age).strip().isdigit():
        return False, "Age must be a number."
    age_val = int(age)
    if age_val < 1 or age_val > 120:
        return False, "Enter a realistic age (1-120)."
    return True, ""


def validate_full_name(name: str) -> bool:
    """Require a real name: min 3 chars, not purely numeric."""
    if not name:
        return False
    name = name.strip()
    if len(name) < 3:
        return False
    if name.replace(" ", "").isdigit():
        return False
    return True


def passwords_match(password: str, confirm: str) -> bool:
    return bool(password) and password == confirm


def password_strength(password: str):
    """
    Score a password from 0-4 and return (score, label, color_key).
    color_key maps to a key inside utils.theme.COLORS.
    """
    if not password:
        return 0, "Very Weak", "error"

    score = 0
    if len(password) >= 8:
        score += 1
    if re.search(r"[A-Z]", password):
        score += 1
    if re.search(r"[a-z]", password) and re.search(r"\d", password):
        score += 1
    if re.search(r"[!@#$%^&*(),.?\":{}|<>_\-]", password):
        score += 1

    labels = {
        0: ("Very Weak", "error"),
        1: ("Weak", "error"),
        2: ("Fair", "warning"),
        3: ("Good", "warning"),
        4: ("Strong", "success"),
    }
    label, color_key = labels[score]
    return score, label, color_key


def password_requirements(password: str):
    """
    Return an ordered list of (label, is_met) tuples describing the
    individual password requirements, for a live checklist UI.
    """
    password = password or ""
    return [
        ("At least 8 characters", len(password) >= 8),
        ("Contains an uppercase letter", bool(re.search(r"[A-Z]", password))),
        ("Contains a lowercase letter", bool(re.search(r"[a-z]", password))),
        ("Contains a number", bool(re.search(r"\d", password))),
        ("Contains a special character", bool(re.search(r"[!@#$%^&*(),.?\":{}|<>_\-]", password))),
    ]


def validate_signup_form(full_name, email, phone, age, password, confirm, terms_accepted):
    """
    Aggregate validation for the Signup form.
    Returns list[str] of error messages (empty list = valid).
    """
    errors = []

    if not validate_full_name(full_name):
        errors.append("Please enter your full name (min 3 characters).")

    if not validate_email(email):
        errors.append("Please enter a valid email address.")

    if not validate_phone(phone):
        errors.append("Please enter a valid 10-digit phone number.")

    age_ok, age_msg = validate_age(age)
    if not age_ok:
        errors.append(age_msg)

    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters long.")

    if not passwords_match(password, confirm):
        errors.append("Passwords do not match.")

    if not terms_accepted:
        errors.append("You must accept the Terms & Conditions.")

    return errors

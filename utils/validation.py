"""HeartGuard AI — Input validation. Never fabricate missing medical data;
reject or flag out-of-range values instead of silently accepting them."""

RANGES = {
    "age": (1, 120),
    "height": (100, 230),
    "weight": (20, 300),
    "ap_hi": (70, 250),
    "ap_lo": (40, 160),
    "trestbps": (70, 250),
    "chol": (100, 600),
    "thalch": (60, 220),
    "oldpeak": (0, 10),
}


def validate_numeric(name, value, allow_none=False):
    if value in (None, "", "unknown"):
        if allow_none:
            return None, None
        return None, f"{name} is required."
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None, f"{name} must be a number."
    lo, hi = RANGES.get(name, (None, None))
    if lo is not None and not (lo <= v <= hi):
        return None, f"{name} must be between {lo} and {hi}."
    return v, None


def validate_email(email):
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return False
    return True

"""
theme.py
--------
Central design-token file for HeartCare AI.
Every colour, font and spacing value used across the application is
defined here so the whole UI stays visually consistent and easy to re-skin.
"""

# ----------------------------------------------------------------------
# COLOUR PALETTE  (AI + Healthcare, bright / premium / futuristic)
# ----------------------------------------------------------------------
COLORS = {
    "bg":              "#F8FCFF",   # App background
    "bg_secondary":    "#EEF8FF",   # Secondary background / panels
    "primary":         "#2563EB",   # Primary AI Blue
    "cyan":            "#00C2FF",   # Machine Learning Cyan
    "purple":          "#7C3AED",   # Neural Purple accent
    "card":            "#FFFFFF",   # Glass card background
    "border":          "#D6E8FF",   # Card / input borders
    "text":            "#0F172A",   # Primary text
    "text_secondary":  "#64748B",   # Secondary / muted text
    "success":         "#22C55E",
    "warning":         "#F59E0B",
    "error":           "#EF4444",
    "glow":            "#BFE3FF",   # Soft glow behind cards
    "white":           "#FFFFFF",
}

# Gradient stops used for backgrounds / buttons (Blue -> Cyan)
GRADIENT = ["#2563EB", "#3E82F1", "#57A1F5", "#71C0F9", "#8ADFFD", "#00C2FF"]

# ----------------------------------------------------------------------
# TYPOGRAPHY
# ----------------------------------------------------------------------
FONT_FAMILY = "Segoe UI"

FONTS = {
    "logo":        (FONT_FAMILY, 26, "bold"),
    "h1":          (FONT_FAMILY, 25, "bold"),
    "h2":          (FONT_FAMILY, 16, "bold"),
    "subtitle":    (FONT_FAMILY, 13, "normal"),
    "body":        (FONT_FAMILY, 13, "normal"),
    "body_bold":   (FONT_FAMILY, 13, "bold"),
    "small":       (FONT_FAMILY, 11, "normal"),
    "button":      (FONT_FAMILY, 14, "bold"),
    "field_label": (FONT_FAMILY, 12, "bold"),
}

# ----------------------------------------------------------------------
# SPACING / GEOMETRY
# ----------------------------------------------------------------------
RADIUS = {
    "card": 24,
    "input": 12,
    "button": 14,
}

WINDOW = {
    "width": 1100,
    "height": 700,
    "min_width": 940,
    "min_height": 620,
}

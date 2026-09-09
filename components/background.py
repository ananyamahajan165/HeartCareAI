"""
background.py
--------------
A static tkinter Canvas that renders the AI + Healthcare themed
background used behind every auth screen:

    - Soft blue -> cyan gradient
    - Soft glowing decorative circles
    - A subtle DNA helix outline
    - Faint medical cross glyphs
    - A scattering of small static AI accent dots

Everything is drawn once (no animation loop, no moving parts, no ECG
waveform) so the UI stays calm, professional, and free of any startup
or per-frame redraw cost. Low-opacity colours and thin strokes keep it
subtle so it never competes with the foreground glass card.
"""

import math
import random
import tkinter as tk

from utils.theme import COLORS


class DecorativeBackground(tk.Canvas):
    """A purely static, professionally themed background canvas.

    Kept as a thin subclass of tk.Canvas (no .after()-based redraw loop)
    so it never animates. `start()` / `stop()` are retained as harmless
    no-ops so any existing call sites keep working without changes.
    """

    def __init__(self, master, width=1100, height=700, **kwargs):
        super().__init__(
            master, width=width, height=height,
            highlightthickness=0, bd=0, bg=COLORS["bg"], **kwargs
        )
        self.width = width
        self.height = height

        self._draw_gradient()
        self._draw_glow_circles()
        self._draw_dna_helix()
        self._draw_medical_crosses()
        self._draw_static_accent_dots()

    # ------------------------------------------------------------------
    # Static (drawn once) decorative layers
    # ------------------------------------------------------------------
    def _draw_gradient(self):
        """Vertical blue -> cyan tinted gradient using thin bands."""
        top = (0xF8, 0xFC, 0xFF)
        bottom = (0xEA, 0xF6, 0xFF)
        steps = 90
        for i in range(steps):
            t = i / steps
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            color = f"#{r:02x}{g:02x}{b:02x}"
            y0 = int(self.height * i / steps)
            y1 = int(self.height * (i + 1) / steps)
            self.create_rectangle(0, y0, self.width, y1, fill=color, outline="")

    def _draw_glow_circles(self):
        spots = [
            (self.width * 0.16, self.height * 0.20, 150, COLORS["glow"]),
            (self.width * 0.86, self.height * 0.16, 175, "#E3D6FF"),
            (self.width * 0.10, self.height * 0.86, 160, "#CFF3FF"),
            (self.width * 0.90, self.height * 0.84, 185, COLORS["glow"]),
        ]
        for cx, cy, r, color in spots:
            for i, alpha_r in enumerate([r, r * 0.7, r * 0.45]):
                self.create_oval(
                    cx - alpha_r, cy - alpha_r, cx + alpha_r, cy + alpha_r,
                    fill=color, outline="", stipple="gray25" if i == 0 else "gray12"
                )

    def _draw_dna_helix(self):
        """A faint decorative double-helix outline near the left edge."""
        x_center = self.width * 0.06
        amplitude = 30
        points_a, points_b = [], []
        for y in range(0, self.height, 6):
            phase = y / 55
            xa = x_center + amplitude * math.sin(phase)
            xb = x_center + amplitude * math.sin(phase + math.pi)
            points_a.extend([xa, y])
            points_b.extend([xb, y])
        if len(points_a) >= 4:
            self.create_line(*points_a, fill="#C9E4FF", width=2, smooth=True)
        if len(points_b) >= 4:
            self.create_line(*points_b, fill="#DCEBFF", width=2, smooth=True)
        for y in range(0, self.height, 26):
            phase = y / 55
            xa = x_center + amplitude * math.sin(phase)
            xb = x_center + amplitude * math.sin(phase + math.pi)
            self.create_line(xa, y, xb, y, fill="#DCEBFF", width=1)

    def _draw_medical_crosses(self):
        random.seed(7)
        positions = [(random.uniform(0.25, 0.95) * self.width,
                      random.uniform(0.05, 0.95) * self.height) for _ in range(6)]
        for x, y in positions:
            s = 9
            self.create_rectangle(x - s, y - s / 3, x + s, y + s / 3, fill="#DCEEFF", outline="")
            self.create_rectangle(x - s / 3, y - s, x + s / 3, y + s, fill="#DCEEFF", outline="")

    def _draw_static_accent_dots(self):
        """A calm, fixed scattering of small AI-accent dots (no motion)."""
        random.seed(3)
        for _ in range(18):
            x = random.uniform(0, self.width)
            y = random.uniform(0, self.height)
            r = random.uniform(1.5, 2.6)
            color = random.choice([COLORS["primary"], COLORS["cyan"], COLORS["purple"]])
            self.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="", stipple="gray50")

    # ------------------------------------------------------------------
    # No-op lifecycle methods kept for backwards compatibility with call
    # sites that previously started/stopped the animation loop.
    # ------------------------------------------------------------------
    def start(self):
        pass

    def stop(self):
        pass


# Backwards-compatible alias — some modules may still import the old name.
AnimatedBackground = DecorativeBackground

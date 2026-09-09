"""
app.py
------
Top-level CTk application window. Handles:
  - Window setup (light theme, sizing, centering)
  - Immediate, direct startup on the Login page (no splash/fade-in)
  - Switching between the Login, Signup and Dashboard frames
"""

import customtkinter as ctk

from utils.theme import COLORS, FONTS, WINDOW
from utils import session
from database.db_manager import DatabaseManager
from components.custom_widgets import GradientButton
from ui.login_page import LoginPage
from ui.signup_page import SignupPage
from dashboard.patient_dashboard import PatientDashboard


class HeartCareApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("HeartCare AI — Intelligent Heart Disease Prediction System")
        self.geometry(f"{WINDOW['width']}x{WINDOW['height']}")
        self.minsize(WINDOW["min_width"], WINDOW["min_height"])
        self.configure(fg_color=COLORS["bg"])
        self._center_window(WINDOW["width"], WINDOW["height"])

        self.db = None
        self.db_error = None
        try:
            self.db = DatabaseManager()
        except Exception as exc:  # noqa: BLE001 - never let a DB issue crash the app
            self.db_error = str(exc)

        self.current_frame = None
        self.logged_in_user = None

        # Open directly on the Login page — no splash screen, no fade-in,
        # no startup delay of any kind.
        if self.db is None:
            self._show_db_error()
        else:
            self.show_login()

    # ------------------------------------------------------------------
    def _center_window(self, width, height):
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        x = int((screen_w - width) / 2)
        y = int((screen_h - height) / 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    # ------------------------------------------------------------------
    def _switch_frame(self, new_frame):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = new_frame
        self.current_frame.pack(fill="both", expand=True)

    def show_login(self, prefill_email: str = None):
        if self.db is None:
            self._show_db_error()
            return

        page = LoginPage(
            self, db=self.db,
            on_login_success=self._on_login_success,
            on_go_signup=self.show_signup,
            width=WINDOW["width"], height=WINDOW["height"],
        )

        # Prefer an explicit prefill (e.g. just after signup); otherwise
        # fall back to a previously "remembered" e-mail, if any.
        check_remember = False
        email_to_fill = prefill_email
        if not email_to_fill:
            remembered = session.get_remembered_email()
            if remembered:
                email_to_fill = remembered
                check_remember = True

        if email_to_fill:
            page.email_field.entry.insert(0, email_to_fill)
        if check_remember:
            page.remember_var.set(True)

        self._switch_frame(page)

    def show_signup(self):
        if self.db is None:
            self._show_db_error()
            return

        page = SignupPage(
            self, db=self.db,
            on_signup_success=lambda email: self.show_login(prefill_email=email),
            on_go_login=self.show_login,
            width=WINDOW["width"], height=WINDOW["height"],
        )
        self._switch_frame(page)

    # ------------------------------------------------------------------
    def _on_login_success(self, user_row):
        """Authentication succeeded — store the session and hand off to
        the temporary Patient Dashboard."""
        self.logged_in_user = user_row
        self._show_dashboard(user_row)

    def _show_dashboard(self, user_row):
        page = PatientDashboard(
            self, user=user_row, on_logout=self._handle_logout,
            width=WINDOW["width"], height=WINDOW["height"],
        )
        self._switch_frame(page)

    def _handle_logout(self):
        """Clear the current session and return to Login."""
        self.logged_in_user = None
        self.show_login()

    # ------------------------------------------------------------------
    def _show_db_error(self):
        """Shown instead of crashing if the SQLite database could not be
        opened/created (e.g. permissions issue, missing/locked file)."""
        frame = ctk.CTkFrame(self, fg_color=COLORS["bg"])
        center = ctk.CTkFrame(frame, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            center, text="⚠", font=ctk.CTkFont(size=40), text_color=COLORS["error"]
        ).pack(pady=(0, 12))

        ctk.CTkLabel(
            center, text="Database Unavailable", font=ctk.CTkFont(*FONTS["h1"]),
            text_color=COLORS["text"]
        ).pack()

        ctk.CTkLabel(
            center,
            text="HeartCare AI couldn't connect to its local database.\n"
                 "Please restart the application. If the problem continues,\n"
                 "contact your administrator.",
            font=ctk.CTkFont(*FONTS["body"]), text_color=COLORS["text_secondary"],
            justify="center"
        ).pack(pady=(8, 24))

        GradientButton(center, "Retry", command=self._retry_db_connection).pack()

        self._switch_frame(frame)

    def _retry_db_connection(self):
        try:
            self.db = DatabaseManager()
            self.db_error = None
        except Exception as exc:  # noqa: BLE001
            self.db_error = str(exc)
            self._show_db_error()
            return
        self.show_login()

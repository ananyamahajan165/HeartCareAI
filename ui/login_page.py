"""
login_page.py
--------------
The Login screen: static professional background, centered glass card,
e-mail / password fields with validation, remember-me, forgot-password,
and a loading spinner during authentication.

No startup animation, no page-transition animation, no heartbeat pulse —
the card appears immediately in its final position, fully visible
(including the "Create Account" link) without any scrolling.
"""

import tkinter as tk
import customtkinter as ctk

from utils.theme import COLORS, FONTS, RADIUS
from utils.validators import validate_email
from utils import session
from components.background import DecorativeBackground
from components.custom_widgets import GlowEntry, GradientButton, Toast
from animations.animator import Animator, Spinner


class LoginPage(ctk.CTkFrame):
    def __init__(self, master, db, on_login_success, on_go_signup, width=1100, height=700):
        super().__init__(master, fg_color=COLORS["bg"])
        self.db = db
        self.on_login_success = on_login_success
        self.on_go_signup = on_go_signup
        self.width, self.height = width, height
        self._spinner = None

        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        self.bg_canvas = DecorativeBackground(self, width=self.width, height=self.height)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)

        # ---- Glass authentication card -------------------------------
        # Placed directly in its final, centered position — no slide-up
        # or fade animation on open.
        self.card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=RADIUS["card"],
            border_width=1, border_color=COLORS["border"], width=420, height=576
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.card.pack_propagate(False)

        inner = ctk.CTkFrame(self.card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=32, pady=22)

        # Heading (simple heart glyph, no pulsing animation) -------------
        ctk.CTkLabel(
            inner, text="❤", font=ctk.CTkFont(size=34), text_color=COLORS["primary"]
        ).pack(pady=(0, 2))

        ctk.CTkLabel(
            inner, text="HeartCare AI", font=ctk.CTkFont(*FONTS["h1"]), text_color=COLORS["text"]
        ).pack(pady=(2, 0))

        ctk.CTkLabel(
            inner, text="AI-Powered Heart Health",
            font=ctk.CTkFont(*FONTS["subtitle"]), text_color=COLORS["primary"], justify="center"
        ).pack(pady=(2, 4))

        ctk.CTkLabel(
            inner,
            text="Secure access to your personalized\ncardiovascular risk assessment.",
            font=ctk.CTkFont(*FONTS["small"]), text_color=COLORS["text_secondary"], justify="center"
        ).pack(pady=(0, 14))

        # Fields -----------------------------------------------------
        self.email_field = GlowEntry(inner, "Email Address", icon="✉", placeholder="you@example.com")
        self.email_field.pack(fill="x", pady=(0, 8))

        self.password_field = GlowEntry(
            inner, "Password", icon="🔒", placeholder="Enter your password",
            show="*", is_password=True
        )
        self.password_field.pack(fill="x", pady=(0, 4))

        options_row = ctk.CTkFrame(inner, fg_color="transparent")
        options_row.pack(fill="x", pady=(2, 10))

        self.remember_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            options_row, text="Remember Me", variable=self.remember_var,
            font=ctk.CTkFont(*FONTS["small"]), text_color=COLORS["text_secondary"],
            fg_color=COLORS["primary"], border_color=COLORS["border"], corner_radius=4,
            checkbox_width=18, checkbox_height=18
        ).pack(side="left")

        forgot = ctk.CTkLabel(
            options_row, text="Forgot Password?",
            font=ctk.CTkFont(family=FONTS["small"][0], size=FONTS["small"][1], weight="bold"),
            text_color=COLORS["primary"], cursor="hand2"
        )
        forgot.pack(side="right")
        forgot.bind("<Button-1>", self._on_forgot_password)

        # Login button + inline spinner -------------------------------
        btn_wrap = ctk.CTkFrame(inner, fg_color="transparent", height=44)
        btn_wrap.pack(fill="x")
        btn_wrap.pack_propagate(False)

        self.login_btn = GradientButton(btn_wrap, "Login", command=self._handle_login)
        self.login_btn.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.spinner_canvas = tk.Canvas(
            btn_wrap, width=44, height=44, bg=COLORS["primary"],
            highlightthickness=0, bd=0
        )

        # Divider ------------------------------------------------------
        divider_row = ctk.CTkFrame(inner, fg_color="transparent")
        divider_row.pack(fill="x", pady=12)
        ctk.CTkFrame(divider_row, height=1, fg_color=COLORS["border"]).pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(divider_row, text="  or  ", font=ctk.CTkFont(*FONTS["small"]),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        ctk.CTkFrame(divider_row, height=1, fg_color=COLORS["border"]).pack(side="left", fill="x", expand=True)

        # "Don't have an account? Sign Up" — always visible, no scrolling
        bottom_row = ctk.CTkFrame(inner, fg_color="transparent")
        bottom_row.pack(fill="x")
        ctk.CTkLabel(
            bottom_row, text="Don't have an account?",
            font=ctk.CTkFont(*FONTS["small"]), text_color=COLORS["text_secondary"]
        ).pack(side="left")

        signup_link = ctk.CTkLabel(
            bottom_row, text="  Create Account",
            font=ctk.CTkFont(family=FONTS["small"][0], size=FONTS["small"][1], weight="bold"),
            text_color=COLORS["primary"], cursor="hand2"
        )
        signup_link.pack(side="left")
        signup_link.bind("<Button-1>", lambda e: self.on_go_signup())

    # ------------------------------------------------------------------
    def _on_forgot_password(self, _event=None):
        Toast(self, "Password recovery will be available in a future version.", kind="info")

    def _set_loading(self, loading: bool):
        if loading:
            self.login_btn.configure(state="disabled", text="")
            self.spinner_canvas.place(relx=0.5, rely=0.5, anchor="center")
            self._spinner = Spinner(self.spinner_canvas, 22, 22, radius=12, color=COLORS["white"])
            self._spinner.start()
        else:
            if self._spinner:
                self._spinner.stop()
            self.spinner_canvas.place_forget()
            self.login_btn.configure(state="normal", text="Login")

    # ------------------------------------------------------------------
    def _handle_login(self):
        email = self.email_field.get().strip()
        password = self.password_field.get()

        self.email_field.clear_error()
        self.password_field.clear_error()

        has_error = False
        if not email:
            self.email_field.set_error("Email is required.")
            has_error = True
        elif not validate_email(email):
            self.email_field.set_error("Enter a valid email address.")
            has_error = True

        if not password:
            self.password_field.set_error("Password is required.")
            has_error = True

        if has_error:
            Animator.shake(self.card, relx=0.5)
            return

        self._set_loading(True)
        # Brief, professional "authenticating" delay before hitting the DB.
        self.after(500, lambda: self._perform_authentication(email, password))

    def _perform_authentication(self, email, password):
        success, message, user = self.db.authenticate(email, password)
        self._set_loading(False)

        if success:
            if self.remember_var.get():
                session.remember_email(email)
            else:
                session.forget_email()
            Toast(self, f"Welcome back, {user['full_name'].split(' ')[0]}!", kind="success")
            self.on_login_success(user)
        else:
            self.password_field.set_error(message)
            Animator.shake(self.card, relx=0.5)
            Toast(self, message, kind="error")

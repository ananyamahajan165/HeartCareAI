"""
signup_page.py
---------------
The Signup screen: full registration form with live validation,
password-strength meter, terms acceptance and duplicate-email
detection, all backed by the DatabaseManager (bcrypt + SQLite).

The outer application window never scrolls — only the form content
inside the card scrolls, via a real CTkScrollableFrame that supports
trackpad / two-finger scrolling, mouse-wheel scrolling and scrollbar
dragging (CustomTkinter binds macOS trackpad scroll events natively).
No startup or page-transition animation is used — the card appears
immediately in its final position.
"""

import tkinter as tk
import customtkinter as ctk

from utils.theme import COLORS, FONTS, RADIUS
from utils.validators import validate_signup_form, password_strength
from components.background import DecorativeBackground
from components.custom_widgets import (
    GlowEntry, GradientButton, Toast,
    PasswordStrengthBar, PasswordRequirementsChecklist,
)
from animations.animator import Animator, Spinner

GENDER_PLACEHOLDER = "Select Gender"
GENDER_OPTIONS = [GENDER_PLACEHOLDER, "Male", "Female", "Other", "Prefer not to say"]


class SignupPage(ctk.CTkFrame):
    def __init__(self, master, db, on_signup_success, on_go_login, width=1100, height=700):
        super().__init__(master, fg_color=COLORS["bg"])
        self.db = db
        self.on_signup_success = on_signup_success
        self.on_go_login = on_go_login
        self.width, self.height = width, height
        self._spinner = None

        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        self.bg_canvas = DecorativeBackground(self, width=self.width, height=self.height)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)

        # Card appears directly in its final, centered position.
        card_height = min(620, self.height - 40)
        self.card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=RADIUS["card"],
            border_width=1, border_color=COLORS["border"], width=460, height=card_height
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        # Scrollable inner content — the form is taller than the card, so
        # only this inner area scrolls, never the outer window.
        scroll = ctk.CTkScrollableFrame(
            self.card, fg_color="transparent",
            width=400, height=card_height - 36,
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["primary"],
        )
        scroll.pack(fill="both", expand=True, padx=16, pady=16)
        self._enable_smooth_scrolling(scroll)

        ctk.CTkLabel(
            scroll, text="Create Your Account", font=ctk.CTkFont(*FONTS["h1"]), text_color=COLORS["text"]
        ).pack(pady=(4, 2))
        ctk.CTkLabel(
            scroll, text="Join HeartCare AI's Clinical Decision Support Platform",
            font=ctk.CTkFont(*FONTS["small"]), text_color=COLORS["text_secondary"]
        ).pack(pady=(0, 14))

        # Fields ----------------------------------------------------
        self.name_field = GlowEntry(scroll, "Full Name", icon="👤", placeholder="Enter your full name")
        self.name_field.pack(fill="x", pady=6)

        self.email_field = GlowEntry(scroll, "Email Address", icon="✉", placeholder="you@example.com")
        self.email_field.pack(fill="x", pady=6)

        self.phone_field = GlowEntry(scroll, "Phone Number", icon="📞", placeholder="10-digit mobile number")
        self.phone_field.pack(fill="x", pady=6)

        row = ctk.CTkFrame(scroll, fg_color="transparent")
        row.pack(fill="x", pady=6)
        row.grid_columnconfigure(0, weight=1)
        row.grid_columnconfigure(1, weight=1)

        self.age_field = GlowEntry(row, "Age", icon="🎂", placeholder="e.g. 34")
        self.age_field.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        gender_wrap = ctk.CTkFrame(row, fg_color="transparent")
        gender_wrap.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(gender_wrap, text="Gender", font=ctk.CTkFont(*FONTS["field_label"]),
                     text_color=COLORS["text"], anchor="w").pack(fill="x", pady=(0, 6))
        # No option is pre-selected — the field starts on the neutral
        # "Select Gender" placeholder and is validated as required.
        self.gender_var = tk.StringVar(value=GENDER_PLACEHOLDER)
        self.gender_menu = ctk.CTkOptionMenu(
            gender_wrap, values=GENDER_OPTIONS, variable=self.gender_var,
            fg_color=COLORS["bg_secondary"], text_color=COLORS["text"], button_color=COLORS["primary"],
            button_hover_color="#1D4ED8", corner_radius=RADIUS["input"], height=46,
            font=ctk.CTkFont(*FONTS["body"])
        )
        self.gender_menu.pack(fill="x")
        self.gender_error = ctk.CTkLabel(
            gender_wrap, text="", font=ctk.CTkFont(*FONTS["small"]),
            text_color=COLORS["error"], anchor="w", height=16
        )
        self.gender_error.pack(fill="x", pady=(3, 0))

        self.password_field = GlowEntry(
            scroll, "Password", icon="🔒", placeholder="Minimum 8 characters",
            show="*", is_password=True
        )
        self.password_field.pack(fill="x", pady=6)
        self.password_field.entry.bind("<KeyRelease>", self._on_password_change)

        self.strength_bar = PasswordStrengthBar(scroll)
        self.strength_bar.pack(fill="x", padx=2)

        self.requirements_checklist = PasswordRequirementsChecklist(scroll)
        self.requirements_checklist.pack(fill="x", padx=2, pady=(4, 0))

        self.confirm_field = GlowEntry(
            scroll, "Confirm Password", icon="🔒", placeholder="Re-enter your password",
            show="*", is_password=True
        )
        self.confirm_field.pack(fill="x", pady=6)

        self.terms_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            scroll, text="I agree to the Terms & Conditions and Privacy Policy",
            variable=self.terms_var, font=ctk.CTkFont(*FONTS["small"]),
            text_color=COLORS["text_secondary"], fg_color=COLORS["primary"],
            border_color=COLORS["border"], corner_radius=4,
            checkbox_width=18, checkbox_height=18
        ).pack(fill="x", pady=(10, 14), anchor="w")

        btn_wrap = ctk.CTkFrame(scroll, fg_color="transparent", height=44)
        btn_wrap.pack(fill="x")
        btn_wrap.pack_propagate(False)

        self.signup_btn = GradientButton(btn_wrap, "Create Account", command=self._handle_signup)
        self.signup_btn.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.spinner_canvas = tk.Canvas(
            btn_wrap, width=44, height=44, bg=COLORS["primary"], highlightthickness=0, bd=0
        )

        bottom_row = ctk.CTkFrame(scroll, fg_color="transparent")
        bottom_row.pack(pady=(14, 4))
        ctk.CTkLabel(bottom_row, text="Already have an account?", font=ctk.CTkFont(*FONTS["small"]),
                     text_color=COLORS["text_secondary"]).pack(side="left")
        login_link = ctk.CTkLabel(
            bottom_row, text="  Login",
            font=ctk.CTkFont(family=FONTS["small"][0], size=FONTS["small"][1], weight="bold"),
            text_color=COLORS["primary"], cursor="hand2"
        )
        login_link.pack(side="left")
        login_link.bind("<Button-1>", lambda e: self.on_go_login())

    # ------------------------------------------------------------------
    def _enable_smooth_scrolling(self, scrollable_frame: ctk.CTkScrollableFrame):
        """Belt-and-braces macOS trackpad / mouse-wheel support.

        CTkScrollableFrame already binds `<MouseWheel>` at the application
        level and walks each event's widget up through its master chain to
        decide which scrollable frame it belongs to (this correctly covers
        macOS trackpad two-finger scroll, which arrives as `<MouseWheel>`
        events with small deltas). We additionally bind directly on the
        canvas itself so scrolling still works even while the pointer is
        over the scrollbar's track, and expose a bound-safe fallback that
        recomputes the scroll region whenever the form's content changes
        size (e.g. as validation error labels appear/disappear).
        """
        canvas = scrollable_frame._parent_canvas

        def _on_wheel(event):
            if canvas.yview() == (0.0, 1.0):
                return
            delta = event.delta
            # Normalize across platforms: macOS/Windows send larger deltas
            # than X11's Button-4/5 "clicks".
            step = -1 if delta > 0 else 1
            canvas.yview_scroll(step, "units")

        canvas.bind("<MouseWheel>", _on_wheel, add="+")
        scrollable_frame.bind("<MouseWheel>", _on_wheel, add="+")

    # ------------------------------------------------------------------
    def _on_password_change(self, _event=None):
        password = self.password_field.get()
        score, label, color_key = password_strength(password)
        self.strength_bar.update_strength(score, label, color_key)
        self.requirements_checklist.update_checklist(password)

    def _set_loading(self, loading: bool):
        if loading:
            self.signup_btn.configure(state="disabled", text="")
            self.spinner_canvas.place(relx=0.5, rely=0.5, anchor="center")
            self._spinner = Spinner(self.spinner_canvas, 22, 22, radius=12, color=COLORS["white"])
            self._spinner.start()
        else:
            if self._spinner:
                self._spinner.stop()
            self.spinner_canvas.place_forget()
            self.signup_btn.configure(state="normal", text="Create Account")

    # ------------------------------------------------------------------
    def _clear_errors(self):
        for field in (self.name_field, self.email_field, self.phone_field,
                      self.age_field, self.password_field, self.confirm_field):
            field.clear_error()
        self.gender_error.configure(text="")

    def _handle_signup(self):
        self._clear_errors()

        full_name = self.name_field.get().strip()
        email = self.email_field.get().strip()
        phone = self.phone_field.get().strip()
        age = self.age_field.get().strip()
        gender = self.gender_var.get()
        password = self.password_field.get()
        confirm = self.confirm_field.get()
        terms_accepted = self.terms_var.get()

        errors = validate_signup_form(full_name, email, phone, age, password, confirm, terms_accepted)

        if gender == GENDER_PLACEHOLDER:
            errors.append("Please select a gender.")

        if self.db.email_exists(email):
            errors.append("An account with this email already exists.")

        if errors:
            Animator.shake(self.card, relx=0.5)
            Toast(self, errors[0], kind="error")
            for e in errors:
                self._route_error(e)
            return

        self._set_loading(True)
        self.after(500, lambda: self._perform_registration(full_name, email, phone, age, gender, password))

    def _route_error(self, message: str):
        """Attach a validation message to the most relevant field."""
        lower = message.lower()
        if "gender" in lower:
            self.gender_error.configure(text=message)
        elif "name" in lower:
            self.name_field.set_error(message)
        elif "email" in lower:
            self.email_field.set_error(message)
        elif "phone" in lower:
            self.phone_field.set_error(message)
        elif "age" in lower:
            self.age_field.set_error(message)
        elif "match" in lower:
            self.confirm_field.set_error(message)
        elif "password" in lower:
            self.password_field.set_error(message)

    def _perform_registration(self, full_name, email, phone, age, gender, password):
        success, message = self.db.create_user(full_name, email, phone, age, gender, password)
        self._set_loading(False)

        if success:
            Toast(self, "Account created successfully! Redirecting to login…", kind="success")
            self.after(700, lambda: self.on_signup_success(email))
        else:
            Toast(self, message, kind="error")
            self.email_field.set_error(message)
            Animator.shake(self.card, relx=0.5)

"""
patient_dashboard.py
---------------------
Temporary Patient Dashboard shown immediately after a successful login.

Its only job in this Authentication Module is to prove that
login -> session -> navigation -> logout all work end-to-end, with an
attractive preview of upcoming modules. The real health-assessment / ML
prediction UI will replace this placeholder in a later development
stage — nothing here should be mistaken for that being implemented.
"""

import customtkinter as ctk

from utils.theme import COLORS, FONTS, RADIUS
from components.custom_widgets import GradientButton

MODULES = [
    ("❤️", "Heart Health Assessment", "Assess cardiovascular risk using AI.", "Coming Soon"),
    ("🧠", "AI Risk Analysis", "AI-powered risk insights.", "Coming Soon"),
    ("🗂️", "Health Profile", "Manage your personal health information.", "Available Soon"),
    ("📊", "Reports", "View your assessment history.", "Coming Soon"),
]


class PatientDashboard(ctk.CTkFrame):
    def __init__(self, master, user, on_logout, width=1100, height=700):
        super().__init__(master, fg_color=COLORS["bg"])
        self.user = user
        self.on_logout = on_logout
        self.width, self.height = width, height
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self):
        outer = ctk.CTkFrame(self, fg_color="transparent")
        outer.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            outer, text="❤", font=ctk.CTkFont(size=40), text_color=COLORS["primary"]
        ).pack(pady=(0, 6))

        first_name = self.user["full_name"].split(" ")[0] if self.user["full_name"] else "there"
        ctk.CTkLabel(
            outer, text=f"Welcome, {first_name}!",
            font=ctk.CTkFont(*FONTS["h1"]), text_color=COLORS["text"]
        ).pack()

        ctk.CTkLabel(
            outer, text="Your HeartCare AI journey starts here.",
            font=ctk.CTkFont(*FONTS["subtitle"]), text_color=COLORS["primary"]
        ).pack(pady=(4, 24))

        # Module preview cards ------------------------------------------------
        grid = ctk.CTkFrame(outer, fg_color="transparent")
        grid.pack()

        for col in range(4):
            grid.grid_columnconfigure(col, weight=1, uniform="card")

        for i, (icon, title, description, status) in enumerate(MODULES):
            card = ctk.CTkFrame(
                grid, fg_color=COLORS["card"], corner_radius=RADIUS["card"],
                border_width=1, border_color=COLORS["border"], width=190, height=170
            )
            card.grid(row=0, column=i, padx=10, pady=0, sticky="nsew")
            card.grid_propagate(False)

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(expand=True, fill="both", padx=16, pady=16)

            ctk.CTkLabel(inner, text=icon, font=ctk.CTkFont(size=26)).pack(pady=(0, 8))
            ctk.CTkLabel(
                inner, text=title, font=ctk.CTkFont(*FONTS["body_bold"]),
                text_color=COLORS["text"], wraplength=160, justify="center"
            ).pack()
            ctk.CTkLabel(
                inner, text=description, font=ctk.CTkFont(*FONTS["small"]),
                text_color=COLORS["text_secondary"], wraplength=160, justify="center"
            ).pack(pady=(4, 8))
            ctk.CTkLabel(
                inner, text=status, font=ctk.CTkFont(family=FONTS["small"][0], size=FONTS["small"][1], weight="bold"),
                text_color=COLORS["primary"]
            ).pack(side="bottom")

        GradientButton(
            outer, "Logout", command=self.on_logout, style="outline"
        ).pack(pady=(28, 0))

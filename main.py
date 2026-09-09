"""
main.py
-------
Entry point for the HeartCare AI Authentication Module.

Run with:
    python main.py

Requirements (see requirements.txt):
    customtkinter, bcrypt, pillow
"""

from ui.app import HeartCareApp


def main():
    app = HeartCareApp()
    app.mainloop()


if __name__ == "__main__":
    main()

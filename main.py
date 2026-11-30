"""
main.py
Punto de entrada de AutomaticPlant.
Ejecutar: python main.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow
from ui.login_window import LoginWindow


def main():
    # Authentication remains opt-in so the existing application workflow is unchanged.
    auth_enabled = os.getenv("AUTOMATICPLANT_AUTH", "1").strip().lower() in {
        "1", "true", "yes", "on"
    }
    if auth_enabled:
        login = LoginWindow()
        login.mainloop()
        if not login.session:
            return
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()

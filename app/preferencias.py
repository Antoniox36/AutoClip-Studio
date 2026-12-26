"""Non-project UI preferences. No media paths or transcript text."""

import json
import sys

from PySide6.QtWidgets import QApplication

from recursos import STATE

FILE = STATE / "ajustes.json"


def restore(window):
    if "--self-test" in sys.argv:
        return
    try:
        data = json.loads(FILE.read_text("utf8"))
        screen = QApplication.primaryScreen().availableGeometry()
        window.resize(
            min(screen.width() - 24, max(780, int(data["ancho"]))),
            min(screen.height() - 42, max(630, int(data["alto"]))),
        )
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        pass


def save(window):
    if "--self-test" in sys.argv or window.isMinimized() or window.isMaximized():
        return
    try:
        FILE.write_text(json.dumps({"ancho": window.width(), "alto": window.height()}), "utf8")
    except OSError:
        pass

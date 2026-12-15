"""chesscoach.app — mechanically split from Chess.py."""

import sys
from PyQt5.QtWidgets import QApplication, QToolTip
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from .constants import APP_NAME, APP_VERSION, ORG_NAME
from .config import (
    cfg, setup_file_logging, file_log, install_excepthook, engine_registry
)
from .widgets import make_dark_palette, make_app_icon
from .panel import ControlPanel
from .selftest import run_self_checks
from .session import replay_cli


def main():
    if "--selftest" in sys.argv:
        sys.exit(run_self_checks())
    if "--replay" in sys.argv:
        sys.exit(replay_cli(sys.argv[1:]))

    # Must be set BEFORE QApplication so logical px / overlay windows / mss
    # capture rect stay consistent on scaled (125/150/200 %) displays.
    if QApplication.instance() is None:                 # (attributes only take effect before the app exists)
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
            QApplication.setHighDpiScaleFactorRoundingPolicy(
                Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 9))
    app.setPalette(make_dark_palette())
    app.setWindowIcon(make_app_icon())

    setup_file_logging()
    install_excepthook()
    try:
        engine_registry.seed(str(cfg["stockfish_path"] or ""), str(cfg["maia_path"] or ""))
    except Exception as exc:
        file_log(f"engine registry seed failed: {exc}")
    file_log(f"{APP_NAME} {APP_VERSION} started")

    import signal
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    QToolTip.setFont(QFont("Segoe UI", 9))
    panel = ControlPanel()
    panel.show()
    sys.exit(app.exec_())



if __name__ == "__main__":
    sys.exit(main())

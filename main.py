#!/usr/bin/env python3
"""Reaction Paper application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root imports resolve when launched as a script.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _run_self_test(*, hardware: bool = False) -> int:
    """Non-interactive diagnostics for packaged and source runs."""
    from config.settings import Settings
    from src.diagnostics.health_check import all_required_pass, run_health_checks
    from src.utils.logger import setup_logging

    try:
        settings = Settings.load()
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL settings: {exc}", file=sys.stderr)
        return 1

    setup_logging(settings.log_file, settings.log_level)
    rows = run_health_checks(
        settings,
        test_camera=hardware,
        test_audio=hardware,
    )
    failed = False
    for name, status, detail in rows:
        print(f"{status:4}  {name}: {detail}")
        if status == "FAIL":
            failed = True
    if failed or not all_required_pass(rows):
        return 1
    print("Self-test passed.")
    return 0


def _install_crash_hook(settings) -> None:  # noqa: ANN001
    if not settings.enable_local_crash_reports:
        return
    import sys as _sys

    from src.diagnostics.crash_reporter import write_crash_report

    prior = _sys.excepthook

    def _hook(exc_type, exc_value, exc_tb) -> None:  # noqa: ANN001
        write_crash_report(exc_type, exc_value, exc_tb, logs_dir=settings.log_file.parent / "crashes")
        if prior is not _hook:
            prior(exc_type, exc_value, exc_tb)
        else:
            _sys.__excepthook__(exc_type, exc_value, exc_tb)

    _sys.excepthook = _hook


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--self-test" in args:
        return _run_self_test(hardware="--hardware-test" in args)
    if "--hardware-test" in args and "--self-test" not in args:
        return _run_self_test(hardware=True)

    from PySide6.QtWidgets import QApplication, QMessageBox

    from config.settings import Settings
    from src.core.exceptions import ConfigurationError, ReactionPaperError
    from src.ui.main_window import MainWindow
    from src.utils.logger import get_logger, setup_logging

    try:
        settings = Settings.load()
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1

    setup_logging(settings.log_file, settings.log_level)
    _install_crash_hook(settings)
    from src.diagnostics.performance_monitor import configure_performance_monitor

    configure_performance_monitor(settings.enable_performance_monitor)
    logger = get_logger("main")
    logger.info(
        "Starting %s v%s (env=%s)",
        settings.app_name,
        settings.app_version,
        settings.app_env,
    )

    app = QApplication(sys.argv)
    app.setApplicationName(settings.app_name)
    app.setApplicationVersion(settings.app_version)

    try:
        window = MainWindow(settings)
        window.show()
    except ReactionPaperError as exc:
        logger.exception("Failed to create main window")
        QMessageBox.critical(None, "Startup Error", str(exc))
        return 1
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected startup failure")
        QMessageBox.critical(None, "Startup Error", f"Unexpected error: {exc}")
        return 1

    app.aboutToQuit.connect(window.shutdown_services)
    code = app.exec()
    # Ensure ordered teardown completed before Python starts finalizing C extensions.
    window.shutdown_services()
    logger.info("Application exited with code %s", code)
    return int(code)


if __name__ == "__main__":
    raise SystemExit(main())

"""AnimationManager and confetti tests (offscreen Qt)."""

from __future__ import annotations

import sys

import pytest
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from src.ui.animations.animation_manager import AnimationManager
from src.ui.animations.confetti import ConfettiOverlay


@pytest.fixture
def qt_app(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QGuiApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app
    for _ in range(8):
        app.processEvents()


def test_reduced_motion_fade_sets_final_opacity(qt_app) -> None:
    host = QWidget()
    host.resize(200, 200)
    mgr = AnimationManager(enable_animations=True, reduced_motion=True)
    mgr.fade_in(host, duration_ms=300, end_opacity=1.0)
    assert host.windowOpacity() == 1.0 or _opacity_from_effect(host) == 1.0


def test_score_countup_final_value_reduced_motion(qt_app) -> None:
    label = QLabel("0")
    mgr = AnimationManager(
        enable_animations=True,
        reduced_motion=True,
        score_duration_ms=500,
    )
    mgr.animate_score_countup(label, 0, 42, duration_ms=500)
    assert label.text() == "42"


def test_confetti_cleanup_clears_particles(qt_app) -> None:
    overlay = ConfettiOverlay(max_particles=20, reduced_motion=False, duration_ms=0)
    overlay.resize(300, 200)
    overlay.start()
    assert overlay.particle_count > 0
    overlay.cleanup()
    assert overlay.particle_count == 0
    assert overlay.isHidden()


def test_confetti_reduced_motion_no_persistent_particles(qt_app) -> None:
    overlay = ConfettiOverlay(max_particles=50, reduced_motion=True)
    overlay.resize(300, 200)
    overlay.start()
    assert overlay.particle_count == 0


def _opacity_from_effect(host: QWidget) -> float:
    from PySide6.QtWidgets import QGraphicsOpacityEffect

    effect = host.graphicsEffect()
    if isinstance(effect, QGraphicsOpacityEffect):
        return effect.opacity()
    return host.windowOpacity()
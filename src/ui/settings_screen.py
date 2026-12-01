"""User preferences editor (JSON via UIPreferences)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.reports.report_config import ALLOWED_TEMPLATES
from src.ui.data_management_panel import DataManagementPanel
from src.ui.preferences import UIPreferences, preferences_from_settings


class SettingsScreen(QWidget):
    back_requested = Signal()
    settings_saved = Signal(object)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Settings")
        title.setObjectName("AppTitle")
        root.addWidget(title)

        tabs = QTabWidget()
        tabs.addTab(self._build_appearance_tab(), "Appearance")
        tabs.addTab(self._build_audio_tab(), "Audio")
        tabs.addTab(self._build_gameplay_tab(), "Gameplay")
        tabs.addTab(self._build_accessibility_tab(), "Accessibility")
        tabs.addTab(self._build_reports_tab(), "Reports")
        tabs.addTab(DataManagementPanel(settings), "Data & privacy")
        tabs.addTab(self._build_dev_tab(), "Dev")
        root.addWidget(tabs, stretch=1)

        actions = QHBoxLayout()
        back = QPushButton("Back")
        back.clicked.connect(self.back_requested.emit)
        save = QPushButton("Save")
        save.setObjectName("PrimaryButton")
        save.clicked.connect(self._on_save)
        actions.addWidget(back)
        actions.addStretch(1)
        actions.addWidget(save)
        root.addLayout(actions)

        self.reload()

    def reload(self) -> None:
        """Refresh controls from current ``settings``."""
        theme = getattr(self.settings, "ui_theme", "dark")
        idx = self._theme_combo.findData(theme)
        if idx >= 0:
            self._theme_combo.setCurrentIndex(idx)
        self._reduced_motion.setChecked(bool(getattr(self.settings, "enable_reduced_motion", False)))
        self._enable_animations.setChecked(bool(getattr(self.settings, "enable_animations", True)))

        sound_on = bool(
            getattr(self.settings, "enable_sound", False)
            or getattr(self.settings, "enable_sound_effects", True)
        )
        self._enable_sound.setChecked(sound_on)
        self._master.setValue(_volume_to_slider(getattr(self.settings, "master_volume", 0.7)))
        self._sfx.setValue(_volume_to_slider(getattr(self.settings, "sfx_volume", 0.8)))
        self._music.setValue(_volume_to_slider(getattr(self.settings, "music_volume", 0.85)))
        self._enable_bgm.setChecked(bool(getattr(self.settings, "enable_background_music", False)))
        music_path = getattr(self.settings, "background_music_path", "")
        self._music_path.setText(str(music_path))

        self._show_countdown.setChecked(getattr(self.settings, "show_countdown", True))
        self._show_score.setChecked(getattr(self.settings, "show_score", True))
        self._show_streak.setChecked(getattr(self.settings, "show_streak", True))

        self._high_contrast.setChecked(getattr(self.settings, "enable_high_contrast_mode", False))
        self._keyboard_nav.setChecked(getattr(self.settings, "enable_keyboard_navigation", True))
        self._flash_effects.setChecked(getattr(self.settings, "enable_flash_effects", False))

        tpl = getattr(self.settings, "pdf_template", "photobooth")
        tidx = self._pdf_template.findData(tpl)
        if tidx >= 0:
            self._pdf_template.setCurrentIndex(tidx)
        self._template_selector.setChecked(
            getattr(self.settings, "enable_report_template_selector", True)
        )
        self._quick_export.setChecked(getattr(self.settings, "enable_quick_pdf_export", True))

        self._version_label.setText(
            f"{self.settings.app_name} v{self.settings.app_version} — Phase 6"
        )

    def collect_preferences(self) -> UIPreferences:
        base = preferences_from_settings(self.settings)
        base.ui_theme = self._theme_combo.currentData()
        base.enable_reduced_motion = self._reduced_motion.isChecked()
        base.enable_animations = self._enable_animations.isChecked()
        base.enable_sound_effects = self._enable_sound.isChecked()
        base.master_volume = _slider_to_volume(self._master.value())
        base.sfx_volume = _slider_to_volume(self._sfx.value())
        base.music_volume = _slider_to_volume(self._music.value())
        base.enable_background_music = self._enable_bgm.isChecked()
        music_path = self._music_path.text().strip()
        if music_path:
            base.background_music_path = music_path
        base.show_countdown = self._show_countdown.isChecked()
        base.show_score = self._show_score.isChecked()
        base.show_streak = self._show_streak.isChecked()
        base.enable_high_contrast_mode = self._high_contrast.isChecked()
        base.enable_keyboard_navigation = self._keyboard_nav.isChecked()
        base.enable_flash_effects = self._flash_effects.isChecked()
        base.pdf_template = self._pdf_template.currentData()
        base.enable_report_template_selector = self._template_selector.isChecked()
        base.enable_quick_pdf_export = self._quick_export.isChecked()
        return base

    def _on_save(self) -> None:
        prefs = self.collect_preferences()
        self.settings_saved.emit(prefs)

    def _build_appearance_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self._theme_combo = QComboBox()
        for name in ("dark", "light"):
            self._theme_combo.addItem(name.title(), name)
        self._reduced_motion = QCheckBox("Reduced motion")
        self._enable_animations = QCheckBox("Enable animations")
        form.addRow("Theme", self._theme_combo)
        form.addRow(self._reduced_motion)
        form.addRow(self._enable_animations)
        return w

    def _build_audio_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self._enable_sound = QCheckBox("Enable sound effects")
        self._enable_bgm = QCheckBox("Enable background music")
        self._master = QSlider(Qt.Orientation.Horizontal)
        self._master.setRange(0, 100)
        self._sfx = QSlider(Qt.Orientation.Horizontal)
        self._sfx.setRange(0, 100)
        self._music = QSlider(Qt.Orientation.Horizontal)
        self._music.setRange(0, 100)
        self._music_path = QLineEdit()
        browse = QPushButton("Browse…")
        browse.clicked.connect(self._browse_music_path)
        path_row = QHBoxLayout()
        path_row.addWidget(self._music_path, stretch=1)
        path_row.addWidget(browse)
        form.addRow(self._enable_sound)
        form.addRow(self._enable_bgm)
        form.addRow("Master volume", self._master)
        form.addRow("SFX volume", self._sfx)
        form.addRow("Music volume", self._music)
        form.addRow("Music file", path_row)
        return w

    def _browse_music_path(self) -> None:
        start = self._music_path.text().strip() or str(Path.home())
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            "Select background music",
            start,
            "Audio (*.mp3 *.wav *.ogg);;All files (*)",
        )
        if chosen:
            self._music_path.setText(chosen)

    def _build_gameplay_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self._show_countdown = QCheckBox("Show countdown timer")
        self._show_score = QCheckBox("Show score")
        self._show_streak = QCheckBox("Show streak")
        form.addRow(self._show_countdown)
        form.addRow(self._show_score)
        form.addRow(self._show_streak)
        return w

    def _build_accessibility_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self._high_contrast = QCheckBox("High contrast")
        self._keyboard_nav = QCheckBox("Keyboard navigation hints")
        self._flash_effects = QCheckBox("Flash effects")
        form.addRow(self._high_contrast)
        form.addRow(self._keyboard_nav)
        form.addRow(self._flash_effects)
        return w

    def _build_reports_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        self._pdf_template = QComboBox()
        for name in sorted(ALLOWED_TEMPLATES):
            self._pdf_template.addItem(name.title(), name)
        self._template_selector = QCheckBox("Enable template selector in preview")
        self._quick_export = QCheckBox("Enable quick PDF export")
        form.addRow("Default template", self._pdf_template)
        form.addRow(self._template_selector)
        form.addRow(self._quick_export)
        return w

    def _build_dev_tab(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self._version_label = QLabel("")
        self._version_label.setObjectName("Muted")
        self._version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._version_label)
        lay.addStretch(1)
        return w


def _volume_to_slider(value: float) -> int:
    return int(max(0.0, min(1.0, float(value))) * 100)


def _slider_to_volume(value: int) -> float:
    return max(0.0, min(1.0, value / 100.0))
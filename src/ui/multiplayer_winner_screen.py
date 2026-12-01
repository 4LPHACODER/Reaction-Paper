"""Winner announcement and podium."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from src.core.enums import ExpressionLabel
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.ui.animations.confetti import ConfettiOverlay
from src.ui.components.winner_podium import WinnerPodium
from src.ui.design_system.icon_manager import expression_path

try:
    from PySide6.QtSvgWidgets import QSvgWidget
except ImportError:  # pragma: no cover
    QSvgWidget = None  # type: ignore[misc, assignment]

if TYPE_CHECKING:
    from config.settings import Settings
    from src.ui.animations.animation_manager import AnimationManager


class MultiplayerWinnerScreen(QWidget):
    continue_requested = Signal()
    main_menu_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._settings: Settings | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)

        self._title = QLabel("Winners")
        self._title.setObjectName("HomeTitle")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._title)

        hero = QFrame()
        hero.setObjectName("WinnerHero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 20, 20, 20)
        hero_layout.setSpacing(12)

        icon_row = QHBoxLayout()
        icon_row.addStretch(1)
        self._celebration_icon: QSvgWidget | None = None
        if QSvgWidget is not None:
            try:
                smile_path = expression_path(ExpressionLabel.SMILE)
            except KeyError:
                smile_path = None
            if smile_path is not None and smile_path.is_file():
                self._celebration_icon = QSvgWidget()
                self._celebration_icon.load(str(smile_path))
                self._celebration_icon.setFixedSize(72, 72)
                icon_row.addWidget(self._celebration_icon)
        icon_row.addStretch(1)
        hero_layout.addLayout(icon_row)

        self._subtitle = QLabel("")
        self._subtitle.setObjectName("WinnerCelebration")
        self._subtitle.setWordWrap(True)
        self._subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(self._subtitle)
        layout.addWidget(hero)

        self._podium = WinnerPodium()
        self._podium.setObjectName("WinnerPodiumHost")
        layout.addWidget(self._podium, alignment=Qt.AlignmentFlag.AlignHCenter)

        buttons = QHBoxLayout()
        cont = QPushButton("View Results")
        cont.setObjectName("PrimaryButton")
        cont.clicked.connect(self.continue_requested.emit)
        buttons.addWidget(cont)
        menu = QPushButton("Main Menu")
        menu.clicked.connect(self.main_menu_requested.emit)
        buttons.addWidget(menu)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        layout.addStretch(1)

        self._confetti = ConfettiOverlay(self)
        self._confetti.hide()

    def resizeEvent(self, event) -> None:  # noqa: ANN001, N802
        super().resizeEvent(event)
        if hasattr(self, "_confetti"):
            self._confetti.setGeometry(self.rect())
            self._confetti.raise_()

    def set_settings(self, settings: Settings | None) -> None:
        self._settings = settings

    def set_animation_manager(self, manager: AnimationManager | None) -> None:
        if manager is not None and self._celebration_icon is not None:
            manager.fade_in(self._celebration_icon)

    def set_result(self, result: MultiplayerGameResult | None) -> None:
        if result is None:
            self._subtitle.setText("—")
            self._podium.set_winners([], joint_win=False)
            return
        name_by_id = {p.player_id: p.player_name for p in result.player_results}
        winners = [name_by_id.get(wid, "Player") for wid in result.winner_ids]
        if result.joint_win:
            title = "It's a tie!" if len(winners) > 1 else "Winner"
            names = ", ".join(winners)
            self._subtitle.setText(f"{title}: {names}")
        elif winners:
            self._subtitle.setText(f"Congratulations, {winners[0]}!")
        else:
            self._subtitle.setText("Match complete.")

        ordered: list[tuple[int, str, object]] = []
        for player in sorted(
            result.player_results,
            key=lambda p: (p.final_rank if p.final_rank is not None else 99, p.slot_number),
        ):
            if player.final_rank is not None:
                ordered.append((player.final_rank, player.player_name, player.player_id))
        self._podium.set_winners(ordered, joint_win=result.joint_win)
        self._maybe_celebrate()

    def _maybe_celebrate(self) -> None:
        enable = True
        reduced = False
        if self._settings is not None:
            enable = bool(getattr(self._settings, "enable_confetti", True))
            reduced = bool(getattr(self._settings, "enable_reduced_motion", False))
        if not enable:
            return
        self._confetti.cleanup()
        self._confetti = ConfettiOverlay(self, reduced_motion=reduced)
        self._confetti.setGeometry(self.rect())
        self._confetti.start()
        self._confetti.raise_()
"""Final multiplayer rankings and report actions."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.multiplayer.multiplayer_rankings import (
    RankingEntry,
    rank_race_players,
    rank_survival_players,
)
from src.results.multiplayer_game_result import MultiplayerGameResult
from src.ui.components.ranking_card import RankingCard


class MultiplayerResultsScreen(QWidget):
    main_menu_requested = Signal()
    play_again_requested = Signal()

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._result: MultiplayerGameResult | None = None
        self._report_worker: object | None = None
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(12)

        title = QLabel("Multiplayer Results")
        title.setObjectName("HomeTitle")
        root.addWidget(title)

        hero = QFrame()
        hero.setObjectName("MultiplayerResultsHero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(16, 16, 16, 16)
        self._summary = QLabel("—")
        self._summary.setObjectName("ResultsHeroMeta")
        self._summary.setWordWrap(True)
        self._summary.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(self._summary)
        root.addWidget(hero)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("MultiplayerRankingsScroll")
        self._rank_host = QWidget()
        self._rank_layout = QVBoxLayout(self._rank_host)
        self._rank_layout.setSpacing(10)
        scroll.setWidget(self._rank_host)
        root.addWidget(scroll, stretch=1)

        self._gallery = QLabel("Capture galleries — placeholders (consent-gated).")
        self._gallery.setObjectName("Muted")
        self._gallery.setWordWrap(True)
        root.addWidget(self._gallery)

        report_row = QHBoxLayout()
        self._report_btn = QPushButton("Generate Reports")
        self._report_btn.setObjectName("PrimaryButton")
        self._report_btn.clicked.connect(self._on_report)
        report_row.addWidget(self._report_btn)
        self._report_hint = QLabel("")
        self._report_hint.setObjectName("Muted")
        report_row.addWidget(self._report_hint, stretch=1)
        root.addLayout(report_row)

        btn_row = QHBoxLayout()
        again = QPushButton("Play Again")
        again.setObjectName("PrimaryButton")
        again.clicked.connect(self.play_again_requested.emit)
        btn_row.addWidget(again)
        menu = QPushButton("Main Menu")
        menu.clicked.connect(self.main_menu_requested.emit)
        btn_row.addWidget(menu)
        btn_row.addStretch(1)
        root.addLayout(btn_row)

        self._refresh_report_state()

    def set_report_worker(self, worker: object | None) -> None:
        self._report_worker = worker

    def apply_async_report_metadata(self, metadata: object) -> None:
        hint = getattr(metadata, "summary_hint", None)
        if hint:
            self._report_hint.setText(hint)
        self._report_btn.setEnabled(True)

    def on_report_failed(self, message: str) -> None:
        self._report_hint.setText(f"Unable to generate reports. ({message})")
        self._report_btn.setEnabled(True)

    def set_result(self, result: MultiplayerGameResult | None) -> None:
        self._result = result
        while self._rank_layout.count():
            item = self._rank_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if result is None:
            self._summary.setText("—")
            self._refresh_report_state()
            return
        mode = result.competition_mode.value.replace("_", " ").title()
        self._summary.setText(
            f"{mode} · {result.difficulty.value.title()}\n"
            f"{result.completed_rounds}/{result.total_rounds} rounds completed"
        )
        entries = self._rankings(result)
        names = {p.player_id: p.player_name for p in result.player_results}
        for entry in entries:
            card = RankingCard()
            card.setObjectName("MultiplayerRankingCard")
            card.apply_entry(entry, player_name=names.get(entry.player_id, "Player"))
            self._rank_layout.addWidget(card)
        self._refresh_report_state()

    def _rankings(self, result: MultiplayerGameResult) -> list[RankingEntry]:
        payload = [
            {
                "player_id": p.player_id,
                "slot_number": p.slot_number,
                "total_score": p.total_score,
                "correct_reactions": p.correct_reactions,
                "average_reaction_time": p.average_reaction_time,
                "lives": p.lives_remaining,
                "eliminated": p.eliminated,
            }
            for p in result.player_results
        ]
        from src.multiplayer.multiplayer_game_config import MultiplayerCompetitionMode

        if result.competition_mode == MultiplayerCompetitionMode.SURVIVAL:
            return rank_survival_players(payload)
        return rank_race_players(payload)

    def _refresh_report_state(self) -> None:
        can_generate = bool(
            self.settings.enable_multiplayer_pdf_export
            and getattr(self.settings, "multiplayer_pdf_enabled", True)
            and self._result is not None
        )
        self._report_btn.setEnabled(can_generate)
        if can_generate:
            self._report_hint.setText("Creates individual, group, and winner PDFs when enabled.")
        else:
            self._report_hint.setText("Multiplayer PDF export is disabled in settings.")

    def _on_report(self) -> None:
        if self._result is None:
            return
        from src.reports.multiplayer_report_config import MultiplayerReportConfig

        config = MultiplayerReportConfig.from_settings(self.settings)
        worker = self._report_worker
        if worker is not None and hasattr(worker, "enqueue_multiplayer") and worker.isRunning():
            self._report_btn.setEnabled(False)
            self._report_hint.setText("Creating multiplayer reports…")
            worker.set_active_session(self._result.session_id)
            worker.enqueue_multiplayer(self._result, config)
            return
        try:
            from src.reports.multiplayer_report_generator import generate_multiplayer_reports

            paths = generate_multiplayer_reports(self._result, config)
            self._show_report_paths(paths)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Reports", f"Could not generate reports:\n{exc}")

    def _show_report_paths(self, paths: object) -> None:
        output_dir = getattr(paths, "output_dir", None)
        group = getattr(paths, "group", None)
        winner = getattr(paths, "winner", None)
        individual = getattr(paths, "individual", {}) or {}
        parts = [f"Folder: {output_dir}"]
        if group is not None:
            parts.append(f"Group: {group.name}")
        if winner is not None:
            parts.append(f"Winner: {winner.name}")
        if individual:
            parts.append(f"Individual: {len(individual)} file(s)")
        text = " · ".join(parts)
        self._report_hint.setText(text)
        QMessageBox.information(self, "Reports", "\n".join(parts))
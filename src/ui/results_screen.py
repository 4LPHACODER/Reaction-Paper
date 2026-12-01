"""Post-game summary, capture gallery, and Phase 3 PDF actions."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from config.settings import Settings
from src.capture.image_storage import delete_session_directory
from src.capture.moment_selector import MomentSelector
from src.core.enums import RoundResultStatus
from src.reports.download_filename import face_reaction_pdf_filename
from src.reports.report_config import ReportConfig
from src.reports.report_exporter import export_report
from src.reports.report_manager import ReportManager
from src.results.game_result import GameResult
from src.results.result_manager import ResultManager
from src.ui.components.export_button import ExportButton
from src.ui.components.export_progress import ExportProgressWidget
from src.ui.components.toast_notification import ToastNotification
from src.ui.report_settings_dialog import ReportSettingsDialog


class ResultsScreen(QWidget):
    play_again_requested = Signal()
    main_menu_requested = Signal()
    exit_requested = Signal()
    preview_report_requested = Signal(str)
    history_requested = Signal()
    regenerate_game_report_requested = Signal(object)

    def __init__(self, settings: Settings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._result: GameResult | None = None
        self._report_config = ReportConfig.from_settings(settings)
        self._game_pdf_path: Path | None = None
        self._report_manager = ReportManager(self._report_config)
        self._gallery_filter = "all"
        self._result_manager = ResultManager(
            settings.session_dir,
            atomic_writes=settings.enable_atomic_session_writes,
        )
        self._pdf_enabled = settings.enable_pdf_export
        self._worker: object | None = None
        self._build()

    def set_report_worker(self, worker: object | None) -> None:
        self._worker = worker
        if worker is not None:
            worker.report_ready.connect(self._on_report_ready)
            worker.report_failed.connect(self._on_report_failed)
            worker.report_progress.connect(self._on_report_progress)

    def set_report_config(self, config: ReportConfig) -> None:
        self._report_config = config
        self._report_manager = ReportManager(config)

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 32, 40, 28)
        root.setSpacing(16)

        title = QLabel("Game Results")
        title.setObjectName("HomeTitle")
        root.addWidget(title)

        hero = QFrame()
        hero.setObjectName("ResultsHero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(28, 28, 28, 24)
        hero_layout.setSpacing(12)
        self._hero_score = QLabel("—")
        self._hero_score.setObjectName("ResultsHeroScore")
        self._hero_score.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.summary_label = QLabel("—")
        self.summary_label.setObjectName("ResultsHeroMeta")
        self.summary_label.setWordWrap(True)
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hero_layout.addWidget(self._hero_score)
        hero_layout.addWidget(self.summary_label)

        # Primary CTAs — results show immediately; PDF stays async/non-blocking.
        cta_row = QHBoxLayout()
        cta_row.setSpacing(12)
        play_again = QPushButton("Play Again")
        play_again.setObjectName("PrimaryButton")
        play_again.setMinimumHeight(48)
        play_again.setMinimumWidth(180)
        play_again.clicked.connect(self.play_again_requested.emit)
        cta_row.addWidget(play_again)
        self._download_btn = ExportButton("Download")
        self._download_btn.setObjectName("PrimaryButton")
        self._download_btn.setMinimumHeight(48)
        self._download_btn.setMinimumWidth(160)
        self._download_btn.clicked.connect(self._download)
        cta_row.addWidget(self._download_btn)
        cta_row.addStretch(1)
        hero_layout.addLayout(cta_row)
        root.addWidget(hero)

        self._report_status = QLabel("")
        self._report_status.setObjectName("Muted")
        root.addWidget(self._report_status)

        self._report_toast = ToastNotification(self)
        root.addWidget(self._report_toast)

        self._export_progress = ExportProgressWidget()
        root.addWidget(self._export_progress)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Gallery filter:"))
        self._gallery_filter_box = QComboBox()
        self._gallery_filter_box.addItems(["All", "Success", "Failed"])
        self._gallery_filter_box.currentTextChanged.connect(self._on_gallery_filter)
        filter_row.addWidget(self._gallery_filter_box)
        filter_row.addStretch(1)
        root.addLayout(filter_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("ResultsGalleryScroll")
        gallery_host = QWidget()
        self._gallery_layout = QGridLayout(gallery_host)
        self._gallery_layout.setSpacing(8)
        scroll.setWidget(gallery_host)
        root.addWidget(scroll, stretch=1)

        pdf_row = QHBoxLayout()
        self._preview_btn = ExportButton("Preview Report")
        self._print_btn = ExportButton("Print")
        self._style_btn = ExportButton("Choose Style")
        self._history_btn = ExportButton("View History")
        self._delete_reports_btn = ExportButton("Delete Reports")
        self._delete_photos_btn = QPushButton("Delete Photos")
        for btn in (
            self._preview_btn,
            self._download_btn,
            self._print_btn,
            self._style_btn,
            self._history_btn,
            self._delete_reports_btn,
        ):
            btn.set_pdf_export_enabled(self._pdf_enabled)
            if btn is not self._download_btn:
                pdf_row.addWidget(btn)
        pdf_row.addWidget(self._delete_photos_btn)
        root.addLayout(pdf_row)

        self._preview_btn.clicked.connect(self._preview)
        self._print_btn.clicked.connect(self._open_for_print)
        self._style_btn.clicked.connect(self._choose_style)
        self._history_btn.clicked.connect(self.history_requested.emit)
        self._delete_reports_btn.clicked.connect(self._delete_reports)
        self._delete_photos_btn.clicked.connect(self._delete_photos)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        for label, signal in (
            ("Main Menu", self.main_menu_requested),
            ("Exit", self.exit_requested),
        ):
            btn = QPushButton(label)
            btn.setObjectName("SecondaryButton")
            btn.clicked.connect(signal.emit)
            buttons.addWidget(btn)
        root.addLayout(buttons)

    def set_result(self, result: GameResult) -> None:
        self._result = result
        self._game_pdf_path = None
        rate = f"{result.success_rate:.0f}%" if result.success_rate is not None else "—"
        avg = (
            f"{result.average_reaction_time:.2f}s"
            if result.average_reaction_time is not None
            else "—"
        )
        capture_total = sum(len(rr.capture_moments) for rr in result.round_results)
        if capture_total == 0:
            capture_total = sum(
                1 for rr in result.round_results if rr.capture_path is not None
            )
        self._hero_score.setText(f"{result.total_score}")
        anim = getattr(self.window(), "animation_manager", None)
        if anim is not None and not bool(getattr(self.settings, "enable_reduced_motion", False)):
            anim.fade_in(self._hero_score, duration_ms=500)
        self.summary_label.setText(
            f"{result.player_name} · {result.difficulty.value.title()}\n"
            f"Correct: {result.correct_reactions} / {result.total_rounds} · "
            f"Timeouts: {result.timeout_count} · Captures: {capture_total}\n"
            f"Success rate: {rate} · Avg reaction: {avg} · Best streak: {result.longest_streak}"
        )
        self._populate_gallery(result)
        if (
            self._pdf_enabled
            and self.settings.enable_pdf_generation
            and getattr(self.settings, "pdf_after_game", True)
        ):
            self._set_report_status("Creating…", busy=True)
        elif not self._pdf_enabled:
            self._set_report_status("PDF export disabled in settings.", busy=False)
        else:
            self._set_report_status("Ready", busy=False)

    def apply_game_report_path(self, path: str | Path) -> None:
        self._game_pdf_path = Path(path)
        if self._game_pdf_path.is_file():
            self._set_report_status("Report ready", busy=False)
            self._report_toast.show_message("PDF report is ready — preview or download when you like.")
        else:
            self._set_report_status("Unable to generate report.", busy=False)

    def _set_report_status(self, text: str, *, busy: bool) -> None:
        if text.startswith("Creating"):
            self._report_status.setObjectName("StatusWarn")
        elif text.startswith("Unable"):
            self._report_status.setObjectName("StatusError")
        elif text.startswith("Report ready") or text == "Ready":
            self._report_status.setObjectName("StatusOk")
        else:
            self._report_status.setObjectName("Muted")
        self._report_status.setText(text)
        self._report_status.style().unpolish(self._report_status)
        self._report_status.style().polish(self._report_status)
        for btn in (
            self._preview_btn,
            self._download_btn,
            self._print_btn,
            self._style_btn,
        ):
            btn.set_busy(busy)

    def _on_report_ready(self, report_type: str, metadata: object) -> None:
        if report_type != "game" or self._result is None:
            return
        path = getattr(metadata, "pdf_path", None)
        session_id = getattr(metadata, "session_id", None)
        if session_id is not None and session_id != self._result.session_id:
            return
        if path:
            self.apply_game_report_path(path)

    def _on_report_failed(self, report_type: str, message: str) -> None:
        if report_type == "game":
            self._set_report_status(f"Unable to generate report. ({message})", busy=False)

    def _on_report_progress(self, message: str) -> None:
        self._export_progress.set_message(message)

    def _resolve_game_pdf(self) -> Path | None:
        if self._game_pdf_path is not None and self._game_pdf_path.is_file():
            return self._game_pdf_path
        if self._result is None:
            return None
        paths = self._report_manager.repository.list_session_reports(self._result.session_id)
        game_paths = [p for p in paths if "games" in p.parts]
        if game_paths:
            return game_paths[-1]
        return None

    def _preview(self) -> None:
        path = self._resolve_game_pdf()
        if path is None:
            QMessageBox.information(self, "Preview", "Report is not ready yet.")
            return
        self.preview_report_requested.emit(str(path))

    def _download(self) -> None:
        path = self._resolve_game_pdf()
        if path is None:
            QMessageBox.information(self, "Download", "Report is not ready yet.")
            return
        player = self._result.player_name if self._result is not None else None
        suggested = face_reaction_pdf_filename(player)
        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Download Reaction Paper",
            suggested,
            "PDF files (*.pdf)",
        )
        if not dest:
            return
        try:
            saved = export_report(path, Path(dest), overwrite=True)
            QMessageBox.information(self, "Download", f"Saved to {saved}")
        except OSError as exc:
            QMessageBox.warning(self, "Download", str(exc))

    def _open_for_print(self) -> None:
        path = self._resolve_game_pdf()
        if path is None:
            QMessageBox.information(self, "Print", "Report is not ready yet.")
            return
        self.preview_report_requested.emit(str(path))

    def _choose_style(self) -> None:
        dialog = ReportSettingsDialog(self._report_config, self)
        if dialog.exec() != ReportSettingsDialog.DialogCode.Accepted:
            return
        chosen = dialog.selected_config()
        if chosen is None or self._result is None:
            return
        self._report_config = chosen
        self._report_manager = ReportManager(chosen)
        self.regenerate_game_report_requested.emit(chosen)

    def _delete_reports(self) -> None:
        if self._result is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete Reports",
            "Delete all managed PDF reports for this session?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        removed = self._report_manager.delete_session_reports(self._result.session_id)
        self._game_pdf_path = None
        self._set_report_status(
            "Reports removed." if removed else "No reports found for session.",
            busy=False,
        )

    def _on_gallery_filter(self, label: str) -> None:
        self._gallery_filter = label.lower()
        if self._result is not None:
            self._populate_gallery(self._result)

    def _populate_gallery(self, result: GameResult) -> None:
        while self._gallery_layout.count():
            item = self._gallery_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        columns = 4
        rounds = list(result.round_results)
        if self._gallery_filter == "success":
            rounds = [rr for rr in rounds if rr.is_correct]
        elif self._gallery_filter == "failed":
            rounds = [rr for rr in rounds if not rr.is_correct]
        for index, rr in enumerate(rounds):
            card = QFrame()
            card.setObjectName("Card")
            layout = QVBoxLayout(card)
            status = rr.result_status.value.replace("_", " ").title()
            if rr.result_status == RoundResultStatus.CORRECT:
                status = "✓ " + status
            layout.addWidget(QLabel(f"Round {rr.round_number}: {rr.target_expression.value}"))
            thumb = QLabel()
            thumb.setObjectName("GalleryCaptureThumb")
            thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            thumb.setMinimumHeight(80)
            image_path = rr.capture_path
            if rr.capture_moments:
                pick = MomentSelector.representative_path(
                    rr.capture_moments,
                    result_status=rr.result_status,
                )
                if pick is not None:
                    image_path = pick
            if image_path is not None and Path(image_path).is_file():
                pixmap = QPixmap(str(image_path))
                if not pixmap.isNull():
                    thumb.setPixmap(
                        pixmap.scaled(
                            160,
                            120,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    )
                else:
                    thumb.setText(Path(image_path).name)
            else:
                thumb.setText("No capture")
            layout.addWidget(thumb)
            layout.addWidget(QLabel(status))
            row, col = divmod(index, columns)
            self._gallery_layout.addWidget(card, row, col)

    def _delete_photos(self) -> None:
        if self._result is None or not self._result.capture_consent:
            QMessageBox.information(
                self, "Delete Photos", "No consented captures for this session."
            )
            return
        session_dir = (
            self.settings.project_root
            / "storage"
            / "captures"
            / (f"session_{self._result.session_id}")
        )
        if session_dir.exists():
            delete_session_directory(session_dir, root=self.settings.capture_dir.resolve())
        self._result = self._result_manager.null_capture_paths(self._result)
        self._result_manager.save(self._result)
        self._populate_gallery(self._result)

        if self._pdf_enabled:
            answer = QMessageBox.question(
                self,
                "Delete Reports",
                "Also delete managed PDF reports for this session?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer == QMessageBox.StandardButton.Yes:
                self._report_manager.delete_session_reports(self._result.session_id)
                self._game_pdf_path = None
                self._set_report_status("Photos and reports removed.", busy=False)

        QMessageBox.information(self, "Delete Photos", "Captured photos removed from session.")
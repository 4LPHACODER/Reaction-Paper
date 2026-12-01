"""Phase 7 engine integrity: clocks, deadlines, fair play, ranking guards."""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

import pytest

from config.settings import Settings
from src.ai.detection_result import BoundingBox, DetectionResult
from src.core.enums import (
    DifficultyLevel,
    ExpressionLabel,
    GameState,
    RoundResultStatus,
    TrackingStatus,
    ValidationStatus,
)
from src.game.difficulty import DifficultyConfig
from src.game.game_engine import GameEngine, GameEngineConfig
from src.multiplayer.multiplayer_config import MultiplayerConfig
from src.multiplayer.multiplayer_detection_result import MultiplayerDetectionResult
from src.multiplayer.multiplayer_game_config import (
    MultiplayerCompetitionMode,
    MultiplayerGameConfig,
)
from src.multiplayer.multiplayer_game_engine import MultiplayerGameEngine
from src.multiplayer.multiplayer_game_state import MultiplayerGameState
from src.multiplayer.multiplayer_manager import MultiplayerManager
from tests.conftest import FakeClock
from tests.test_multiplayer_game_engine import (
    _bootstrap as _mp_bootstrap,
)
from tests.test_multiplayer_game_engine import (
    _config as _mp_config,
)
from tests.test_multiplayer_game_engine import (
    _engine as _mp_engine,
)
from tests.test_multiplayer_game_engine import (
    _player_detection,
)


def _sp_engine(
    *,
    rounds: int = 1,
    clock: FakeClock | None = None,
    round_feedback_seconds: float = 0.5,
    round_transition_seconds: float = 1.0,
) -> tuple[GameEngine, FakeClock]:
    clk = clock or FakeClock()
    difficulty = DifficultyConfig(
        level=DifficultyLevel.EASY,
        total_rounds=rounds,
        round_duration_seconds=5.0,
        match_threshold=0.65,
        expression_hold_ms=300,
    )
    engine = GameEngine(
        difficulty,
        engine_config=GameEngineConfig(
            countdown_seconds=0.0,
            round_feedback_seconds=round_feedback_seconds,
            round_transition_seconds=round_transition_seconds,
            require_neutral_reset=False,
        ),
        clock=clk,
    )
    return engine, clk


def _sp_bootstrap(engine: GameEngine) -> None:
    engine.start_setup()
    engine.configure_session(
        "Tester",
        DifficultyConfig(
            level=DifficultyLevel.EASY,
            total_rounds=engine._difficulty.total_rounds,  # noqa: SLF001
            round_duration_seconds=5.0,
            match_threshold=0.65,
            expression_hold_ms=300,
        ),
        False,
    )
    engine.begin_camera_check()
    engine.mark_camera_ready()
    engine.start_countdown()
    engine.advance_countdown(0.0)


def _correct_sp_detection(*, round_id: str, timestamp: float) -> DetectionResult:
    return DetectionResult(
        timestamp=timestamp,
        face_detected=True,
        face_count=1,
        tracking_status=TrackingStatus.TRACKING,
        bounding_box=BoundingBox(0.25, 0.25, 0.75, 0.75),
        detected_expression=ExpressionLabel.SMILE,
        target_expression=ExpressionLabel.SMILE,
        match_score=0.95,
        validation_status=ValidationStatus.CORRECT,
        debug={"round_id": round_id},
    )


def test_sp_transition_deadline_not_before_expiry() -> None:
    engine, clock = _sp_engine(
        rounds=2,
        round_feedback_seconds=1.0,
        round_transition_seconds=2.0,
    )
    _sp_bootstrap(engine)
    rid = str(engine.round_id)
    engine.on_detection(_correct_sp_detection(round_id=rid, timestamp=clock.now))
    assert engine.state == GameState.ROUND_SUCCESS

    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_SUCCESS

    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_SUCCESS

    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_TRANSITION

    clock.advance(1.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_TRANSITION

    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state in {GameState.COUNTDOWN, GameState.ROUND_ACTIVE}


def test_sp_duplicate_success_does_not_double_count() -> None:
    engine, clock = _sp_engine()
    _sp_bootstrap(engine)
    rid = str(engine.round_id)
    engine.on_detection(_correct_sp_detection(round_id=rid, timestamp=clock.now))
    total = engine.snapshot().player.total_score  # type: ignore[union-attr]
    engine.on_detection(_correct_sp_detection(round_id=rid, timestamp=clock.now))
    assert engine.snapshot().player.total_score == total  # type: ignore[union-attr]
    assert len(engine.round_results) == 1


def test_sp_pause_preserves_committed_score() -> None:
    engine, clock = _sp_engine(rounds=2)
    _sp_bootstrap(engine)
    rid1 = str(engine.round_id)
    engine.on_detection(_correct_sp_detection(round_id=rid1, timestamp=clock.now))
    committed = engine.snapshot().player.total_score  # type: ignore[union-attr]

    steps = 0
    while engine.state != GameState.ROUND_ACTIVE and steps < 40:
        steps += 1
        if engine.state == GameState.COUNTDOWN:
            engine.advance_countdown(0.0)
        else:
            clock.advance(0.5)
            engine.advance_after_transition(clock.now)
    assert engine.state == GameState.ROUND_ACTIVE

    engine.pause()
    assert engine.state == GameState.PAUSED
    rid2 = str(engine.round_id)
    engine.on_detection(_correct_sp_detection(round_id=rid2, timestamp=clock.now))
    assert engine.snapshot().player.total_score == committed  # type: ignore[union-attr]

    engine.resume()
    engine.advance_countdown(0.0)
    assert engine.state == GameState.ROUND_ACTIVE
    assert engine.snapshot().player.total_score == committed  # type: ignore[union-attr]


def test_mp_transition_deadline_respects_clock() -> None:
    clock = FakeClock()
    cfg = _mp_config(rounds=2)
    cfg = MultiplayerGameConfig(
        mode=cfg.mode,
        difficulty=cfg.difficulty,
        enabled_expressions=cfg.enabled_expressions,
        countdown_seconds=0.0,
        round_transition_seconds=2.0,
        round_feedback_seconds=1.0,
        require_neutral_reset=False,
        challenge_seed=cfg.challenge_seed,
        starting_lives=cfg.starting_lives,
    )
    engine = MultiplayerGameEngine(cfg, clock=clock)
    players = _mp_bootstrap(engine, clock)
    rid = engine.round_id
    assert rid is not None
    target = engine.snapshot().target_expression
    assert target is not None
    engine.on_player_detection(
        _player_detection(player_id=players[0], round_id=rid, target=target),
        now=clock.now,
    )
    engine.on_player_detection(
        _player_detection(player_id=players[1], round_id=rid, target=target, slot=2),
        now=clock.now,
    )
    assert engine.state == MultiplayerGameState.RESULTS_READY

    engine.advance_after_transition(clock.now)
    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == MultiplayerGameState.RESULTS_READY

    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == MultiplayerGameState.ROUND_TRANSITION

    clock.advance(1.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == MultiplayerGameState.ROUND_TRANSITION

    clock.advance(0.5)
    engine.advance_after_transition(clock.now)
    assert engine.state == MultiplayerGameState.ROUND_ACTIVE


def test_mp_pause_preserves_committed_scores() -> None:
    engine, clock = _mp_engine(rounds=1)
    players = _mp_bootstrap(engine, clock)
    rid = engine.round_id
    assert rid is not None
    target = engine.snapshot().target_expression
    assert target is not None
    engine.on_player_detection(
        _player_detection(player_id=players[0], round_id=rid, target=target),
        now=clock.now,
    )
    score_p0 = engine.snapshot().competitors[0].total_score

    engine.pause()
    engine.on_player_detection(
        _player_detection(player_id=players[1], round_id=rid, target=target, slot=2),
        now=clock.now,
    )
    assert engine.snapshot().competitors[0].total_score == score_p0
    assert engine.snapshot().competitors[1].total_score == 0

    engine.resume()
    engine.advance_countdown(1.0)
    assert engine.snapshot().competitors[0].total_score == score_p0


def test_mp_invalidated_round_not_committed() -> None:
    engine, clock = _mp_engine(rounds=2)
    _mp_bootstrap(engine, clock)
    before_results = len(engine.round_results)
    engine.invalidate_round(reason="ambiguity")
    engine.advance_after_transition(clock.now)
    engine.advance_after_transition(clock.now + 5.0)
    assert len(engine.round_results) == before_results


def test_mp_eliminated_player_cannot_score() -> None:
    engine, clock = _mp_engine(rounds=1, mode=MultiplayerCompetitionMode.SURVIVAL)
    players = _mp_bootstrap(engine, clock)
    engine._competitors[1].eliminated = True  # noqa: SLF001
    rid = engine.round_id
    assert rid is not None
    target = engine.snapshot().target_expression
    assert target is not None
    engine.on_player_detection(
        _player_detection(player_id=players[1], round_id=rid, target=target, slot=2),
        now=clock.now,
    )
    assert engine.snapshot().competitors[1].total_score == 0


def test_manager_camera_error_pauses_active_round() -> None:
    config = replace(
        MultiplayerConfig.from_settings(Settings()),
        pause_on_camera_error=True,
        pause_on_tracking_ambiguity=False,
    )
    manager = MultiplayerManager(config=config)
    engine, clock = _mp_engine(rounds=1)
    _mp_bootstrap(engine, clock)
    manager.apply_fair_play_policies(engine, camera_status="error")
    assert engine.state == MultiplayerGameState.PAUSED


def test_manager_tracking_ambiguity_invalidates_round() -> None:
    config = replace(
        MultiplayerConfig.from_settings(Settings()),
        pause_on_camera_error=False,
        pause_on_tracking_ambiguity=True,
    )
    manager = MultiplayerManager(config=config)
    engine, clock = _mp_engine(rounds=1)
    _mp_bootstrap(engine, clock)
    frame = MultiplayerDetectionResult(
        session_id=uuid4(),
        frame_id=1,
        timestamp=clock.now,
        registered_player_count=2,
        detected_face_count=2,
        assigned_player_count=2,
        ready_player_count=2,
        all_players_ready=True,
        tracking_warning="Reassignment required for one or more players",
        player_results=(),
    )
    manager.apply_fair_play_policies(engine, frame=frame)
    assert engine.snapshot().round_invalidated is True


@pytest.mark.parametrize(
    ("status", "invalidated"),
    [
        (RoundResultStatus.TIMEOUT, False),
        (RoundResultStatus.CORRECT, False),
        (RoundResultStatus.TIMEOUT, True),
    ],
)
def test_survival_life_rules_regression(status: RoundResultStatus, invalidated: bool) -> None:
    from src.multiplayer.reaction_survival import SurvivalModeStrategy

    strategy = SurvivalModeStrategy()
    before = 2
    expected = before if invalidated else (before - 1 if status != RoundResultStatus.CORRECT else before)
    assert (
        strategy.lives_after_round(
            current_lives=before,
            status=status,
            round_invalidated=invalidated,
        )
        == expected
    )


def test_race_mode_never_eliminates_on_failure() -> None:
    from src.multiplayer.reaction_race import RaceModeStrategy

    strategy = RaceModeStrategy()
    for status in (RoundResultStatus.TIMEOUT, RoundResultStatus.ABORTED):
        assert (
            strategy.lives_after_round(
                current_lives=3,
                status=status,
                round_invalidated=False,
            )
            == 3
        )
        assert strategy.is_eliminated(0) is False
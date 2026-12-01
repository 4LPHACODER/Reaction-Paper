"""Factory helpers for legacy vs hybrid expression AI runtimes."""

from __future__ import annotations

from collections.abc import Mapping

from config.settings import Settings
from src.ai.expression_classifier import ExpressionClassifier
from src.ai.gesture_validator import GestureValidator
from src.ai.hybrid_expression_classifier import HybridExpressionClassifier
from src.ai.target_expression_validator import TargetExpressionValidator
from src.core.constants import AMBIGUITY_MARGIN
from src.core.enums import ExpressionLabel


def expression_thresholds(settings: Settings) -> dict[ExpressionLabel, float]:
    return {
        ExpressionLabel.SMILE: settings.smile_threshold,
        ExpressionLabel.SAD: settings.sad_threshold,
        ExpressionLabel.SCREAM: settings.scream_threshold,
        ExpressionLabel.ANGRY: settings.angry_threshold,
    }


def build_classifier(
    settings: Settings,
    *,
    session_thresholds: Mapping[ExpressionLabel, float] | None = None,
    neutral_blendshape_baseline: Mapping[str, float] | None = None,
) -> ExpressionClassifier | HybridExpressionClassifier:
    thresholds = dict(expression_thresholds(settings))
    if session_thresholds:
        thresholds.update(session_thresholds)

    common = dict(
        thresholds=thresholds,
        enabled_expressions=settings.enabled_expressions,
        smoothing_window=settings.expression_smoothing_window,
        ambiguity_margin=getattr(settings, "expression_ambiguity_margin", AMBIGUITY_MARGIN),
        enable_hysteresis=settings.enable_expression_hysteresis,
        hysteresis_exit_delta=settings.expression_hysteresis_exit_delta,
    )
    if not settings.enable_hybrid_expression_classifier:
        return ExpressionClassifier(**common)

    baseline = neutral_blendshape_baseline
    if not settings.enable_neutral_baseline:
        baseline = None

    return HybridExpressionClassifier(
        **common,
        sad_mouth_frown_thr=settings.sad_mouth_frown_threshold,
        sad_inner_brow_thr=settings.sad_inner_brow_threshold,
        sad_pout_thr=settings.sad_pout_threshold,
        sad_max_smile=settings.sad_max_smile_activation,
        neutral_blendshape_baseline=baseline,
    )


def build_validator(settings: Settings) -> GestureValidator | TargetExpressionValidator:
    if not settings.enable_target_aware_validation:
        return GestureValidator(
            match_threshold=settings.expression_match_threshold,
            hold_ms=settings.expression_hold_ms,
        )

    return TargetExpressionValidator(
        expression_match_thresholds=expression_thresholds(settings),
        hold_ms=settings.expression_hold_ms,
        conflict_margin=getattr(settings, "expression_ambiguity_margin", AMBIGUITY_MARGIN),
        legacy_match_threshold=settings.expression_match_threshold,
        enabled=True,
    )
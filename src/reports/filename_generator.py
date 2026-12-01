"""Safe, unique PDF filenames for round and game reports."""

from __future__ import annotations

import re
import secrets
from datetime import datetime

from src.core.enums import ExpressionLabel


def _short_id(length: int = 6) -> str:
    return secrets.token_hex(length // 2 + length % 2)[:length]


def _stamp(dt: datetime | None = None) -> str:
    when = dt or datetime.now()
    return when.strftime("%Y%m%d_%H%M%S")


def _expr_token(expression: str) -> str:
    try:
        return ExpressionLabel(expression.lower()).name
    except ValueError:
        cleaned = re.sub(r"[^A-Za-z0-9]+", "_", expression.strip()).strip("_")
        return (cleaned or "ROUND").upper()


def round_report_filename(
    *,
    round_number: int,
    target_expression: str,
    generated_at: datetime | None = None,
) -> str:
    return (
        f"Reaction_Paper_{_stamp(generated_at)}_{_short_id()}"
        f"_Round_{round_number:03d}_{_expr_token(target_expression)}.pdf"
    )


def game_report_filename(*, generated_at: datetime | None = None) -> str:
    return f"Reaction_Paper_{_stamp(generated_at)}_{_short_id()}_COMPLETE.pdf"

"""Helpers for user-facing Reaction Paper download filenames."""

from __future__ import annotations

import re


def sanitize_player_name_for_filename(name: str | None) -> str:
    raw = (name or "").strip()
    if not raw:
        return "Player"
    cleaned = re.sub(r"[^\w\-]+", "_", raw, flags=re.UNICODE)
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    return cleaned[:40] or "Player"


def face_reaction_pdf_filename(player_name: str | None) -> str:
    """Default Save As name: Face_Reaction_{Player}.pdf"""
    return f"Face_Reaction_{sanitize_player_name_for_filename(player_name)}.pdf"

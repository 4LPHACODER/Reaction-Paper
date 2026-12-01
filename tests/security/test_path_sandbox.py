"""Path sandbox guards for managed storage deletes."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.utils.path_sandbox import assert_under_root, safe_delete_under


def test_assert_under_root_accepts_child(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    child = root / "captures" / "session_1"
    child.mkdir(parents=True)
    resolved = assert_under_root(child, root)
    assert resolved == child.resolve()


def test_assert_under_root_rejects_escape(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    with pytest.raises(ValueError, match="escapes"):
        assert_under_root(outside, root)


def test_assert_under_root_rejects_dotdot(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    trap = root / "captures" / ".." / ".." / "trap"
    trap.mkdir(parents=True)
    with pytest.raises(ValueError):
        assert_under_root(trap, root)


def test_safe_delete_under_file(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    victim = root / "reports" / "leak.pdf"
    victim.parent.mkdir(parents=True)
    victim.write_text("x")
    safe_delete_under(victim, root)
    assert not victim.exists()


def test_safe_delete_under_rejects_outside_file(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("keep")
    with pytest.raises(ValueError):
        safe_delete_under(outside, root)
    assert outside.is_file()


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlink semantics")
def test_safe_delete_under_does_not_follow_escape_symlink(tmp_path: Path) -> None:
    root = tmp_path / "storage"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("protected")
    link = root / "evil_link"
    link.symlink_to(outside)
    with pytest.raises(ValueError):
        safe_delete_under(link, root)
    assert outside.is_file()
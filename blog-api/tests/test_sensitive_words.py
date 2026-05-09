"""Tests for the configurable sensitive-word filter."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.core.config import settings
from src.core.sensitive_words import get_sensitive_word_filter


def _use_words_dir(monkeypatch: pytest.MonkeyPatch, words_dir: Path) -> None:
    monkeypatch.setattr(settings, "SENSITIVE_WORDS_DIR", str(words_dir))
    get_sensitive_word_filter.cache_clear()


def test_sensitive_word_filter_loads_custom_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    words_dir = tmp_path / "words"
    words_dir.mkdir()
    (words_dir / "base.txt").write_text("Alpha\n", encoding="utf-8")
    (words_dir / "custom.txt").write_text("Beta\n", encoding="utf-8")
    (words_dir / "whitelist.txt").write_text("", encoding="utf-8")
    _use_words_dir(monkeypatch, words_dir)

    result = get_sensitive_word_filter().filter("Alpha and beta")

    assert result["filtered_content"] == "***** and ****"
    assert result["hits"] == ["Alpha", "beta"]
    assert result["need_review"] is True


def test_sensitive_word_filter_removes_whitelist_entries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    words_dir = tmp_path / "words"
    words_dir.mkdir()
    (words_dir / "base.txt").write_text("Alpha\nBeta\n", encoding="utf-8")
    (words_dir / "custom.txt").write_text("", encoding="utf-8")
    (words_dir / "whitelist.txt").write_text("Beta\n", encoding="utf-8")
    _use_words_dir(monkeypatch, words_dir)

    result = get_sensitive_word_filter().filter("Alpha and Beta")

    assert result["filtered_content"] == "***** and Beta"
    assert result["hits"] == ["Alpha"]


def test_sensitive_word_filter_allows_missing_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _use_words_dir(monkeypatch, tmp_path / "missing")

    result = get_sensitive_word_filter().filter("Alpha")

    assert result["filtered_content"] == "Alpha"
    assert result["hits"] == []
    assert result["need_review"] is False

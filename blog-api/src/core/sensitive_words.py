"""DFA / trie-backed sensitive-word filter for user-generated content.

Backed by `flashtext`, which compiles the vocabulary into a single
keyword trie and matches in O(n) over the content length — independent
of how many words are in the list. This replaces the earlier per-word
linear scan that re-lowercased the whole comment for every entry.

The filter is a process-wide singleton. Resources are loaded from the
directory configured by `SENSITIVE_WORDS_DIR` on first call (and warmed
up explicitly during FastAPI lifespan startup):

    base.txt       default deployment-local word list
    custom.txt     project-specific additions, owned by operators / CMS
    whitelist.txt  false-positive overrides; pruned after loading

Comments call `get_sensitive_word_filter().filter(content)`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import TypedDict

from flashtext import KeywordProcessor

from src.core.config import settings

_PROJECT_ROOT = Path(__file__).resolve().parents[2]


class FilterResult(TypedDict):
    raw_content: str
    filtered_content: str
    hits: list[str]
    need_review: bool


def _read_words(path: Path) -> list[str]:
    if not path.exists():
        return []
    out: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        out.append(stripped)
    return out


def _resolve_words_dir() -> Path:
    path = Path(settings.SENSITIVE_WORDS_DIR)
    if path.is_absolute():
        return path
    return _PROJECT_ROOT / path


class SensitiveWordFilter:
    def __init__(self) -> None:
        self.processor = KeywordProcessor(case_sensitive=False)
        # Track originals keyed by their casefolded form so we can
        # de-duplicate inserts and drive whitelist removal without
        # reaching into flashtext's internal trie.
        self._words: dict[str, str] = {}

    def load_words(self, path: Path) -> int:
        added = 0
        for word in _read_words(path):
            key = word.casefold()
            if key in self._words:
                continue
            self._words[key] = word
            self.processor.add_keyword(word, "*" * len(word))
            added += 1
        return added

    def remove_whitelist(self, path: Path) -> int:
        removed = 0
        for word in _read_words(path):
            key = word.casefold()
            original = self._words.pop(key, None)
            if original is None:
                continue
            self.processor.remove_keyword(original)
            removed += 1
        return removed

    def filter(self, content: str) -> FilterResult:
        # `span_info=True` so we can report the *original* matched substring
        # in `hits`. The clean_name is the masking glyph string and would
        # be useless for audit logging.
        spans = self.processor.extract_keywords(content, span_info=True)
        hits = sorted({content[start:end] for _, start, end in spans})
        filtered = self.processor.replace_keywords(content)
        return {
            "raw_content": content,
            "filtered_content": filtered,
            "hits": hits,
            "need_review": bool(hits),
        }


def _build_default_filter() -> SensitiveWordFilter:
    words_dir = _resolve_words_dir()
    f = SensitiveWordFilter()
    f.load_words(words_dir / "base.txt")
    f.load_words(words_dir / "custom.txt")
    f.remove_whitelist(words_dir / "whitelist.txt")
    return f


@lru_cache(maxsize=1)
def get_sensitive_word_filter() -> SensitiveWordFilter:
    """Return the process-wide filter, loading resources on first call."""
    return _build_default_filter()

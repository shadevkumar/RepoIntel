"""Size evidence context without making repository-specific relevance decisions.

The intelligence graphs must bound paid-model input, but a bound must not become a
hidden architecture heuristic.  These helpers retain complete JSON records until an
explicit character budget is exhausted and report the omission to the model.  They
never inspect names, keywords, frameworks, or repository identity.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any


def retain_complete_records(
    records: Iterable[dict[str, Any]],
    *,
    maximum_characters: int,
    prefer_recent: bool = False,
) -> tuple[list[dict[str, Any]], bool]:
    """Return whole records that fit a character budget and whether any were omitted.

    Conversation context is selected from newest to oldest because recency is part of
    dialogue semantics. Repository evidence keeps its source order. No record is cut
    into invalid JSON and no content-based ranking is performed here.
    """

    if maximum_characters < 0:
        raise ValueError("maximum_characters must not be negative.")

    candidates = list(records)
    ordered = list(reversed(candidates)) if prefer_recent else candidates
    retained: list[dict[str, Any]] = []
    used_characters = 2  # JSON array brackets.
    for record in ordered:
        record_size = len(json.dumps(record, separators=(",", ":"), default=str))
        separator_size = 1 if retained else 0
        if used_characters + separator_size + record_size > maximum_characters:
            continue
        retained.append(record)
        used_characters += separator_size + record_size

    if prefer_recent:
        retained.reverse()
    return retained, len(retained) != len(candidates)

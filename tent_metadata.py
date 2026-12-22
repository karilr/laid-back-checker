"""Small, UI-independent helpers for tent metadata and occupancy context."""
from __future__ import annotations

import re
from typing import Any, Optional


def parse_rated_capacity(value: Any) -> Optional[int]:
    """Return an exact rated occupant count, or None when it is unknown/open-ended.

    Values such as ``"2인용"`` and legacy numeric values are accepted. Labels
    such as ``"4인용 이상"`` are intentionally not treated as an exact capacity.
    """
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        try:
            number = int(value)
        except (ValueError, OverflowError):
            return None
        return number if number == value and 1 <= number <= 20 else None

    text = str(value).strip()
    if not text or "이상" in text or "미확인" in text:
        return None
    match = re.fullmatch(r"(\d+)\s*(?:인용|인|p|P|명)?", text)
    if not match:
        return None
    number = int(match.group(1))
    return number if 1 <= number <= 20 else None


def is_over_rated_capacity(actual_people: int, rated_capacity: Any) -> bool:
    """Compare actual occupancy with an exact manufacturer-listed capacity."""
    try:
        people = int(actual_people)
    except (TypeError, ValueError, OverflowError):
        return False
    capacity = parse_rated_capacity(rated_capacity)
    return people > 0 and capacity is not None and people > capacity

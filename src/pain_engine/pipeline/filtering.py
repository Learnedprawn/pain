from __future__ import annotations

import re

PAIN_PATTERNS = [
    r"\bi wish\b",
    r"\bwhy (?:isn t|isn't|doesn t|doesn't)\b",
    r"\bthis is annoying\b",
    r"\bfrustrating\b",
    r"\bi hate\b",
    r"\bcan'?t\b",
    r"\bno easy way\b",
    r"\bmanual\b",
    r"\bwaste of time\b",
]

EXCLUSION_PATTERNS = [
    r"\bfor sale\b",
    r"\bhiring\b",
    r"\bshow hn\b",
]


def looks_like_pain_point(text: str) -> bool:
    lowered = text.lower()
    if any(re.search(pattern, lowered) for pattern in EXCLUSION_PATTERNS):
        return False
    return any(re.search(pattern, lowered) for pattern in PAIN_PATTERNS)


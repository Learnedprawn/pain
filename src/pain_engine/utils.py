from __future__ import annotations

import hashlib
import math
import re
from collections import Counter

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "for",
    "i",
    "is",
    "it",
    "my",
    "of",
    "or",
    "our",
    "the",
    "there",
    "this",
    "to",
    "was",
    "why",
}


def normalize_problem_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def stem_token(token: str) -> str:
    for suffix in ("ization", "ation", "tion", "ments", "ment", "ingly", "ingly", "ingly", "ing", "ers", "ies", "ied", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) > len(suffix) + 2:
            if suffix == "ies":
                return token[:-3] + "y"
            return token[: -len(suffix)]
    return token


def meaningful_tokens(text: str) -> set[str]:
    return {
        stem_token(token)
        for token in normalize_problem_text(text).split()
        if len(token) > 2 and token not in STOPWORDS
    }


def deterministic_embedding(text: str, dimensions: int = 24) -> list[float]:
    vector = [0.0 for _ in range(dimensions)]
    for token, count in Counter(normalize_problem_text(text).split()).items():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        for index in range(dimensions):
            vector[index] += ((digest[index] / 255.0) - 0.5) * count
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine_similarity(left: list[float] | None, right: list[float] | None) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right))

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from pain_engine.utils import cosine_similarity, meaningful_tokens, normalize_problem_text


@dataclass
class ClusterCandidate:
    problem_id: int
    problem: str
    target_audience: str
    source: str
    urgency: float
    validity: float
    software_suitability: float
    embedding: list[float]


def _fuzzy_token_overlap(left: str, right: str) -> int:
    left_tokens = meaningful_tokens(left)
    right_tokens = meaningful_tokens(right)
    matches = 0
    unmatched_right = set(right_tokens)
    for left_token in left_tokens:
        for right_token in list(unmatched_right):
            if left_token == right_token or left_token[:6] == right_token[:6]:
                matches += 1
                unmatched_right.remove(right_token)
                break
    return matches


def group_problem_ids(candidates: list[ClusterCandidate], similarity_threshold: float) -> list[list[ClusterCandidate]]:
    groups: list[list[ClusterCandidate]] = []
    for candidate in candidates:
        normalized = normalize_problem_text(candidate.problem)
        matched_group: list[ClusterCandidate] | None = None
        for group in groups:
            anchor = group[0]
            same_text = normalize_problem_text(anchor.problem) == normalized
            similar = cosine_similarity(anchor.embedding, candidate.embedding) >= similarity_threshold
            close_text = SequenceMatcher(None, normalize_problem_text(anchor.problem), normalized).ratio() >= max(
                0.55,
                similarity_threshold - 0.25,
            )
            token_overlap = _fuzzy_token_overlap(anchor.problem, candidate.problem) >= 2
            if same_text or similar or close_text or token_overlap:
                matched_group = group
                break
        if matched_group is None:
            groups.append([candidate])
        else:
            matched_group.append(candidate)
    return groups

from __future__ import annotations


def compute_rank_score(
    frequency: int,
    source_diversity: int,
    urgency: float,
    validity: float,
    software_suitability: float,
) -> float:
    return round(
        (frequency * 0.35)
        + (source_diversity * 0.2)
        + (urgency * 0.15)
        + (validity * 0.15)
        + (software_suitability * 0.15),
        4,
    )


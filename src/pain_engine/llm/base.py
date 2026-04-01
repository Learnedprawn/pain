from __future__ import annotations

from typing import Protocol

from pain_engine.schemas import ExtractionResult


class LLMProvider(Protocol):
    def extract_problem(self, text: str) -> ExtractionResult:
        ...

    def embed_text(self, text: str) -> list[float]:
        ...


from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from pain_engine.schemas import SourceItem


class SourceAdapter(Protocol):
    def fetch(self) -> Iterable[SourceItem]:
        ...


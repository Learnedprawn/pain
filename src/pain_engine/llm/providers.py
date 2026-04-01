from __future__ import annotations

import json
from dataclasses import dataclass

import httpx

from pain_engine.config import Settings
from pain_engine.schemas import ExtractionResult
from pain_engine.utils import deterministic_embedding


PROMPT = """You extract software-solvable pain points from user complaints.
Return strict JSON with keys:
problem, target_audience, urgency, validity, software_suitability, rationale
Scores must be floats between 0 and 1.
If the text is not a real pain point, set validity below 0.4 and explain why.
"""


@dataclass
class MockLLMProvider:
    def extract_problem(self, text: str) -> ExtractionResult:
        lowered = text.lower()
        audience = "general users"
        if "freelance" in lowered:
            audience = "freelancers"
        elif "startup" in lowered or "founder" in lowered:
            audience = "founders"
        urgency = 0.75 if any(token in lowered for token in ["annoying", "frustrating", "hate", "waste"]) else 0.55
        validity = 0.8 if any(token in lowered for token in ["wish", "annoying", "why", "frustrating", "can't"]) else 0.45
        software_suitability = 0.8 if any(token in lowered for token in ["tool", "app", "software", "automation", "platform"]) else 0.65
        sentence = text.strip().split(".")[0].strip()
        problem = sentence if sentence else "Users describe a recurring workflow pain point."
        return ExtractionResult(
            problem=problem[:280],
            target_audience=audience,
            urgency=min(urgency, 1.0),
            validity=min(validity, 1.0),
            software_suitability=min(software_suitability, 1.0),
            rationale="Deterministic mock extraction used for local runs and tests.",
        )

    def embed_text(self, text: str) -> list[float]:
        return deterministic_embedding(text)


@dataclass
class OpenAICompatibleProvider:
    settings: Settings

    def extract_problem(self, text: str) -> ExtractionResult:
        if not self.settings.llm_api_key:
            raise ValueError("PAIN_LLM_API_KEY is required for the OpenAI-compatible provider.")
        payload = {
            "model": self.settings.llm_model,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": text},
            ],
        }
        headers = {"Authorization": f"Bearer {self.settings.llm_api_key}"}
        with httpx.Client(timeout=30.0, headers=headers) as client:
            response = client.post(f"{self.settings.llm_base_url}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
        content = data["choices"][0]["message"]["content"]
        return ExtractionResult.model_validate(json.loads(content))

    def embed_text(self, text: str) -> list[float]:
        return deterministic_embedding(text)


def build_llm_provider(settings: Settings):
    if settings.llm_provider == "openai":
        return OpenAICompatibleProvider(settings=settings)
    return MockLLMProvider()


from typing import Literal

from pydantic import BaseModel, Field, ConfigDict

class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cause: str = Field(
        min_length=1,
        max_length=500
    )

    confidence: Literal["low", "medium", "high"]

    evidence_ids: list[str] = Field(
        min_length=1,
        max_length=10
    )

class Diagnosis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(
        min_length=1,
        max_length=1000
    )

    severity: Literal[
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    ]

    hypotheses: list[Hypothesis] = Field(max_length=3)
    recommendations: list[str] = Field(max_length=5)
    missing_evidence: list[str] = Field(max_length=5)

    requires_human_review: bool
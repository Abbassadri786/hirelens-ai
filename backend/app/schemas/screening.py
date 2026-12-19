from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _coerce_list(value: object) -> list[str]:
    """Normalize legacy JSON values to the API's list contract.

    Older screening rows can contain {} for JSON list columns. Returning []
    here keeps existing records readable without changing their database rows.
    """
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, tuple):
        return [str(item) for item in value]
    if isinstance(value, dict):
        return [str(key) for key in value.keys()]
    return [str(value)]


class ScreeningResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID

    overall_score: float
    keyword_score: float
    semantic_score: float
    experience_score: float
    completeness_score: float
    recommendation: str

    provider: str
    model_name: str
    semantic_backend: str | None = None
    pipeline_version: str | None = None

    matched_skills: list[str] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)
    matched_preferred_skills: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    explanation: str
    resume_sections: dict[str, str] = Field(default_factory=dict)

    bias_flags: list[str] = Field(default_factory=list)
    bias_review_required: bool = False

    processing_ms: int | None = None
    created_at: datetime

    _normalize_lists = field_validator(
        "matched_skills",
        "missing_required_skills",
        "matched_preferred_skills",
        "strengths",
        "concerns",
        "improvement_suggestions",
        "bias_flags",
        mode="before",
    )(_coerce_list)


class ScreeningListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    application_id: UUID
    candidate_name: str
    job_id: UUID
    job_title: str
    submitted_at: datetime
    overall_score: float | None
    recommendation: str | None
    application_status: str
    bias_review_required: bool = False

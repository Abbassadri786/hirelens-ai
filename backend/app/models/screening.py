from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ScreeningResult(Base):
    __tablename__ = "screening_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        index=True,
    )
    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )

    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    keyword_score: Mapped[float] = mapped_column(Float, nullable=False)
    semantic_score: Mapped[float] = mapped_column(Float, nullable=False)
    experience_score: Mapped[float] = mapped_column(Float, nullable=False)
    completeness_score: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(40), nullable=False)

    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)

    # Screening provenance introduced by migration 0006.
    semantic_backend: Mapped[str] = mapped_column(String(40), nullable=False, default="lexical")
    pipeline_version: Mapped[str] = mapped_column(String(20), nullable=False, default="1")

    matched_skills: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    missing_required_skills: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    matched_preferred_skills: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    strengths: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    concerns: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    improvement_suggestions: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    resume_sections: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    redacted_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Fairness fields introduced by migration 0006.
    bias_flags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    bias_review_required: Mapped[bool] = mapped_column(nullable=False, default=False)

    processing_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    application = relationship("Application", backref="screening_result")

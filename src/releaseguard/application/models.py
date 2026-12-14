"""Pydantic models for release specifications and API payloads."""

from datetime import datetime
from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, field_validator


class EnvironmentName(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class QualityGateSpec(BaseModel):
    id: Annotated[str, Field(min_length=1, pattern=r"^[a-z][a-z0-9_-]*$")]
    name: str
    required: bool = True
    description: str | None = None
    # Placeholder for future AI/rule evaluation metadata
    acceptance_criteria: list[str] = Field(default_factory=list)


class ArtifactSpec(BaseModel):
    name: str
    version: str | None = None
    repository: str | None = None


class ReleaseMetadata(BaseModel):
    owner: str | None = None
    team: str | None = None
    target_date: datetime | None = None
    tags: list[str] = Field(default_factory=list)


class ReleaseSpecification(BaseModel):
    """YAML-backed release definition."""

    release_id: Annotated[str, Field(min_length=1)]
    version: Annotated[str, Field(min_length=1)]
    environment: EnvironmentName = EnvironmentName.STAGING
    metadata: ReleaseMetadata = Field(default_factory=ReleaseMetadata)
    artifacts: list[ArtifactSpec] = Field(default_factory=list)
    quality_gates: list[QualityGateSpec] = Field(min_length=1)

    @field_validator("quality_gates")
    @classmethod
    def unique_gate_ids(cls, gates: list[QualityGateSpec]) -> list[QualityGateSpec]:
        ids = [g.id for g in gates]
        if len(ids) != len(set(ids)):
            raise ValueError("quality_gates must have unique ids")
        return gates


class ReadinessCheckResponse(BaseModel):
    gate_id: str
    passed: bool
    message: str
    severity: str


class ReadinessReportResponse(BaseModel):
    release_id: str
    version: str
    status: str
    evaluated_at: datetime
    summary: str
    checks: list[ReadinessCheckResponse]


class EvaluateReleaseRequest(BaseModel):
    spec_path: str | None = Field(
        default=None,
        description="Path to YAML spec relative to specs dir or absolute",
    )
    inline_spec: ReleaseSpecification | None = Field(
        default=None,
        description="Inline release specification (overrides spec_path when set)",
    )
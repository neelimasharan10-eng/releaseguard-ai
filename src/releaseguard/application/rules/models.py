"""Shared models for deterministic rule evaluation."""

from enum import Enum

from pydantic import BaseModel, Field


class FindingSeverity(str, Enum):
    BLOCKER = "blocker"
    WARNING = "warning"
    INFO = "info"


class RuleFinding(BaseModel):
    rule_id: str
    title: str
    passed: bool
    severity: FindingSeverity
    message: str
    evidence_refs: list[str] = Field(default_factory=list)


class RuleSnapshot(BaseModel):
    agent_id: str
    findings: list[RuleFinding] = Field(default_factory=list)
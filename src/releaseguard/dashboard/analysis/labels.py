"""Facts vs AI inference labeling."""

from enum import StrEnum

from releaseguard.application.rules.models import RuleFinding


class FactInferenceLabel(StrEnum):
    CONFIRMED = "Confirmed"
    AI_INFERENCE = "AI inference"


def classify_finding(finding: RuleFinding) -> FactInferenceLabel:
    """Rule findings with evidence refs are confirmed facts."""
    if finding.evidence_refs:
        return FactInferenceLabel.CONFIRMED
    return FactInferenceLabel.AI_INFERENCE


def classify_text_row(*, from_llm_insights: bool) -> FactInferenceLabel:
    if from_llm_insights:
        return FactInferenceLabel.AI_INFERENCE
    return FactInferenceLabel.CONFIRMED
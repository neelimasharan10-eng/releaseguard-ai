from releaseguard.application.rules.models import FindingSeverity, RuleFinding
from releaseguard.dashboard.analysis.labels import (
    FactInferenceLabel,
    classify_finding,
    classify_text_row,
)


def test_classify_finding_with_evidence() -> None:
    f = RuleFinding(
        rule_id="a",
        title="t",
        passed=True,
        severity=FindingSeverity.INFO,
        message="ok",
        evidence_refs=["jira:PROJ-1"],
    )
    assert classify_finding(f) == FactInferenceLabel.CONFIRMED


def test_classify_finding_without_evidence() -> None:
    f = RuleFinding(
        rule_id="a",
        title="t",
        passed=True,
        severity=FindingSeverity.INFO,
        message="ok",
        evidence_refs=[],
    )
    assert classify_finding(f) == FactInferenceLabel.AI_INFERENCE


def test_classify_text_row() -> None:
    assert classify_text_row(from_llm_insights=True) == FactInferenceLabel.AI_INFERENCE
    assert classify_text_row(from_llm_insights=False) == FactInferenceLabel.CONFIRMED
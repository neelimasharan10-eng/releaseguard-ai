"""Default LLM analyzer: structured insights derived only from rule findings."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from releaseguard.application.rules.models import RuleFinding, RuleSnapshot
from releaseguard.domain.ports import LlmAnalyzer


class StubLlmAnalyzer(LlmAnalyzer):
    """No external API calls; narratives are built from rule evidence only."""

    async def analyze(
        self,
        *,
        agent_id: str,
        system_prompt: str,
        rule_snapshot: RuleSnapshot,
        output_model: type[BaseModel],
        extra_context: dict[str, Any] | None = None,
    ) -> BaseModel:
        failed = [f for f in rule_snapshot.findings if not f.passed]
        passed = [f for f in rule_snapshot.findings if f.passed]
        narrative_parts = [
            f"Rule-based analysis for {agent_id}: {len(passed)} check(s) passed, "
            f"{len(failed)} check(s) need attention."
        ]
        for finding in failed[:5]:
            refs = ", ".join(finding.evidence_refs) if finding.evidence_refs else "n/a"
            narrative_parts.append(f"- [{finding.severity.value}] {finding.message} (refs: {refs})")

        narrative = " ".join(narrative_parts)
        payload = _build_payload_from_model(output_model, narrative, rule_snapshot.findings)
        return output_model.model_validate(payload)


def _build_payload_from_model(
    model: type[BaseModel],
    narrative: str,
    findings: list[RuleFinding],
) -> dict[str, Any]:
    """Map rule findings into llm_insights-shaped fields when present on the schema."""

    data: dict[str, Any] = {}
    field_names = set(model.model_fields.keys())
    if "narrative" in field_names:
        data["narrative"] = narrative
    if "key_risks" in field_names:
        data["key_risks"] = [
            f.message for f in findings if not f.passed and f.severity.value != "info"
        ]
    if "highlights" in field_names:
        data["highlights"] = [f.message for f in findings if f.passed][:5]
    if "confidence" in field_names:
        data["confidence"] = 1.0 if findings else 0.0
    return data
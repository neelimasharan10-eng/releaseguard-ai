"""Regression tests for QA Lead golden vs orchestrator assessment."""

from __future__ import annotations

import pytest

from releaseguard.evaluation.report import compare_scenarios


@pytest.mark.asyncio
async def test_orchestrator_matches_qa_lead_golden_decisions() -> None:
    comparisons = await compare_scenarios()
    mismatches = [c for c in comparisons if not c.match]
    assert not mismatches, (
        "QA Lead golden mismatches: "
        + ", ".join(f"{m.scenario_id} expected={m.expected_decision} got={m.orchestrator_decision}" for m in mismatches)
    )
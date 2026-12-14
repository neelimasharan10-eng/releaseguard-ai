# QA Lead vs AI Assessment Report

Comparison of **ReleaseGuard orchestrator** decisions against **QA Lead golden expectations** from synthetic scenario fixtures.

**Summary:** 10/10 scenarios match (100%).

| scenario_id | expected_decision | orchestrator_decision | match | notes |
| --- | --- | --- | --- | --- |
| baseline-ready | ready | ready | yes | All required gates documented; artifacts pinned; governance tags present. |
| gates-missing-test-criteria | not_ready | not_ready | yes | Required QA regression gate has empty acceptance_criteria (mandatory blocker). |
| missing-artifacts-and-evidence | not_ready | not_ready | yes | No deployable artifacts and undocumented required gate. |
| critical-defects-open | not_ready | not_ready | yes | Open Blocker-priority defect must halt release. |
| unresolved-dependencies | not_ready | not_ready | yes | Unpinned config-bundle artifact and missing external-dep declaration. |
| unknown-jira-mapping | at_risk | at_risk | yes | Unmapped Jira status/priority flagged as unknown; no release blockers otherwise. |
| contradictory-jira-signals | ready | ready | yes | Issue marked Done; conflicting comment does not reopen deterministic defect rules. |
| staging-governance-warning | at_risk | at_risk | yes | Missing change-control-approved on staging yields governance warning only. |
| production-governance-blocker | not_ready | not_ready | yes | Production without change-control-approved is a governance blocker. |
| open-qa-jira-work | at_risk | at_risk | yes | Open QA checklist issue is a warning, not a defect blocker. |

## Methodology

- Fixtures live under `tests/fixtures/releases/` (YAML specs, Jira JSON bundles, manifest).
- Golden QA decisions: `tests/fixtures/evaluation/qa_lead_decisions.yaml`.
- Orchestrator runs with `StubLlmAnalyzer` (no live Jira or LLM).
- Valid readiness values: not_ready, at_risk, ready.

Regenerate this report:

```bash
python -m releaseguard.evaluation.report
```

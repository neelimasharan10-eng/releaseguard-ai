"""Compare orchestrator decisions to QA Lead golden expectations."""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from releaseguard.application.orchestrator.orchestrator import ReleaseReadinessOrchestrator
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.infrastructure.llm.stub import StubLlmAnalyzer

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DEFAULT_MANIFEST = _REPO_ROOT / "tests" / "fixtures" / "releases" / "manifest.yaml"
_DEFAULT_QA_DECISIONS = (
    _REPO_ROOT / "tests" / "fixtures" / "evaluation" / "qa_lead_decisions.yaml"
)
_DEFAULT_REPORT = _REPO_ROOT / "docs" / "evaluation" / "qa-vs-ai-assessment-report.md"


@dataclass(frozen=True)
class ScenarioComparison:
    scenario_id: str
    expected_decision: str
    orchestrator_decision: str
    match: bool
    notes: str
    categories: tuple[str, ...] = ()


def load_qa_lead_decisions(path: Path | None = None) -> dict[str, dict[str, Any]]:
    qa_path = path or _DEFAULT_QA_DECISIONS
    raw = yaml.safe_load(qa_path.read_text(encoding="utf-8"))
    by_id: dict[str, dict[str, Any]] = {}
    for row in raw.get("decisions", []):
        by_id[str(row["scenario_id"])] = row
    return by_id


async def compare_scenarios(
    *,
    manifest_path: Path | None = None,
    qa_decisions_path: Path | None = None,
    llm_analyzer: Any | None = None,
) -> list[ScenarioComparison]:
    from releaseguard.evaluation.fixtures import load_jira_issues, load_manifest_entries, load_spec

    manifest = manifest_path or _DEFAULT_MANIFEST
    qa_by_id = load_qa_lead_decisions(qa_decisions_path)
    orchestrator = ReleaseReadinessOrchestrator(
        llm_analyzer=llm_analyzer or StubLlmAnalyzer()
    )

    results: list[ScenarioComparison] = []
    for entry in load_manifest_entries(manifest):
        scenario_id = str(entry["id"])
        golden = qa_by_id.get(scenario_id)
        if golden is None:
            raise KeyError(f"No QA lead decision for scenario_id={scenario_id!r}")

        spec = load_spec(entry["spec"])
        jira_issues = load_jira_issues(entry.get("jira"))
        report = await orchestrator.orchestrate(spec, jira_issues=jira_issues)
        actual = report.overall_status.value
        expected = str(golden["expected_decision"])
        notes = str(golden.get("notes", ""))
        results.append(
            ScenarioComparison(
                scenario_id=scenario_id,
                expected_decision=expected,
                orchestrator_decision=actual,
                match=actual == expected,
                notes=notes,
                categories=tuple(entry.get("categories") or ()),
            )
        )
    return results


def generate_report_markdown(
    comparisons: list[ScenarioComparison],
    *,
    title: str = "QA Lead vs AI Assessment Report",
) -> str:
    matched = sum(1 for c in comparisons if c.match)
    total = len(comparisons)
    lines = [
        f"# {title}",
        "",
        "Comparison of **ReleaseGuard orchestrator** decisions against "
        "**QA Lead golden expectations** from synthetic scenario fixtures.",
        "",
        f"**Summary:** {matched}/{total} scenarios match ({100 * matched // total if total else 0}%).",
        "",
        "| scenario_id | expected_decision | orchestrator_decision | match | notes |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in comparisons:
        match_cell = "yes" if row.match else "**no**"
        safe_notes = row.notes.replace("|", "\\|")
        lines.append(
            f"| {row.scenario_id} | {row.expected_decision} | "
            f"{row.orchestrator_decision} | {match_cell} | {safe_notes} |"
        )
    lines.extend(
        [
            "",
            "## Methodology",
            "",
            "- Fixtures live under `tests/fixtures/releases/` (YAML specs, Jira JSON bundles, manifest).",
            "- Golden QA decisions: `tests/fixtures/evaluation/qa_lead_decisions.yaml`.",
            "- Orchestrator runs with `StubLlmAnalyzer` (no live Jira or LLM).",
            f"- Valid readiness values: {', '.join(s.value for s in ReadinessStatus)}.",
            "",
            "Regenerate this report:",
            "",
            "```bash",
            "python -m releaseguard.evaluation.report",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


async def _async_main(
    *,
    manifest: Path,
    qa_decisions: Path,
    output: Path,
) -> int:
    comparisons = await compare_scenarios(
        manifest_path=manifest,
        qa_decisions_path=qa_decisions,
    )
    mismatches = [c for c in comparisons if not c.match]
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(generate_report_markdown(comparisons), encoding="utf-8")
    if mismatches:
        ids = ", ".join(c.scenario_id for c in mismatches)
        print(f"Wrote report with mismatches: {ids}")
        return 1
    print(f"Wrote report ({len(comparisons)} scenarios, all match)")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate QA vs AI assessment report")
    parser.add_argument("--manifest", type=Path, default=_DEFAULT_MANIFEST)
    parser.add_argument("--qa-decisions", type=Path, default=_DEFAULT_QA_DECISIONS)
    parser.add_argument("--output", type=Path, default=_DEFAULT_REPORT)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_async_main(manifest=args.manifest, qa_decisions=args.qa_decisions, output=args.output)))


if __name__ == "__main__":
    main()
from pathlib import Path

from releaseguard.application.models import ReleaseSpecification
from releaseguard.application.use_cases import EvaluateReleaseReadiness, RuleBasedReadinessEvaluator
from releaseguard.domain.entities import ReadinessStatus
from releaseguard.infrastructure.yaml_specs import YamlReleaseSpecLoader

ROOT = Path(__file__).resolve().parents[1]


def test_evaluate_from_path_ready() -> None:
    use_case = EvaluateReleaseReadiness(
        spec_loader=YamlReleaseSpecLoader(),
        evaluator=RuleBasedReadinessEvaluator(),
        default_specs_dir=ROOT / "specs/examples",
    )
    report = use_case.from_path("minimal-release.yaml")
    assert report.status == ReadinessStatus.READY
    assert report.release_id == "rg-demo-2025-12"


def test_evaluate_inline_at_risk_no_artifacts() -> None:
    spec = ReleaseSpecification(
        release_id="x",
        version="0.0.1",
        quality_gates=[
            {
                "id": "gate",
                "name": "G",
                "required": True,
                "acceptance_criteria": ["ok"],
            }
        ],
    )
    use_case = EvaluateReleaseReadiness(
        spec_loader=YamlReleaseSpecLoader(),
        evaluator=RuleBasedReadinessEvaluator(),
        default_specs_dir=ROOT / "specs/examples",
    )
    report = use_case.from_spec(spec)
    assert report.status == ReadinessStatus.AT_RISK
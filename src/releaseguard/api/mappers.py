"""Map domain entities to API response models."""

from releaseguard.application.models import ReadinessCheckResponse, ReadinessReportResponse
from releaseguard.domain.entities import ReleaseReadinessReport


def to_readiness_response(report: ReleaseReadinessReport) -> ReadinessReportResponse:
    return ReadinessReportResponse(
        release_id=report.release_id,
        version=report.version,
        status=report.status.value,
        evaluated_at=report.evaluated_at,
        summary=report.summary,
        checks=[
            ReadinessCheckResponse(
                gate_id=c.gate_id,
                passed=c.passed,
                message=c.message,
                severity=c.severity.value,
            )
            for c in report.check_results
        ],
    )
"""FastAPI dependency injection."""

from functools import lru_cache

from releaseguard.application.use_cases import (
    EvaluateReleaseReadiness,
    FetchReleaseTicketsByJql,
    RuleBasedReadinessEvaluator,
)
from releaseguard.infrastructure.config import Settings
from releaseguard.infrastructure.config import get_settings as _get_settings
from releaseguard.infrastructure.jira.client import build_jira_client
from releaseguard.infrastructure.yaml_specs import YamlReleaseSpecLoader


def get_settings() -> Settings:
    return _get_settings()


@lru_cache
def get_evaluate_use_case() -> EvaluateReleaseReadiness:
    settings = _get_settings()
    return EvaluateReleaseReadiness(
        spec_loader=YamlReleaseSpecLoader(),
        evaluator=RuleBasedReadinessEvaluator(),
        default_specs_dir=settings.specs_dir,
    )


@lru_cache
def get_fetch_jira_issues_use_case() -> FetchReleaseTicketsByJql:
    settings = _get_settings()
    return FetchReleaseTicketsByJql(jira_reader=build_jira_client(settings))
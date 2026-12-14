"""Load synthetic scenario fixtures (shared by tests and report CLI)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

import yaml
from pydantic import TypeAdapter

from releaseguard.application.models import ReleaseSpecification
from releaseguard.infrastructure.jira.models import JiraReleaseTicket

_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_FIXTURES_ROOT = _REPO_ROOT / "tests" / "fixtures" / "releases"
DEFAULT_MANIFEST = DEFAULT_FIXTURES_ROOT / "manifest.yaml"
_JIRA_ADAPTER: TypeAdapter[list[JiraReleaseTicket]] = TypeAdapter(list[JiraReleaseTicket])


def fixtures_root(root: Path | None = None) -> Path:
    return root or DEFAULT_FIXTURES_ROOT


def load_spec(relative_path: str, *, root: Path | None = None) -> ReleaseSpecification:
    path = fixtures_root(root) / relative_path
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return ReleaseSpecification.model_validate(raw)


def load_jira_issues(relative_path: str | None, *, root: Path | None = None) -> list[JiraReleaseTicket]:
    if not relative_path:
        return []
    path = fixtures_root(root) / relative_path
    raw = json.loads(path.read_text(encoding="utf-8"))
    issues = raw["issues"] if isinstance(raw, dict) else raw
    return _JIRA_ADAPTER.validate_python(issues)


def load_manifest_entries(manifest_path: Path | None = None) -> list[dict[str, Any]]:
    path = manifest_path or DEFAULT_MANIFEST
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return list(data.get("scenarios", []))


def iter_scenarios(manifest_path: Path | None = None) -> Iterator[dict[str, Any]]:
    yield from load_manifest_entries(manifest_path)
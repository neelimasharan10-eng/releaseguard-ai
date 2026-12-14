"""YAML release specification loader."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from releaseguard.application.models import ReleaseSpecification
from releaseguard.domain.ports import ReleaseSpecLoader
from releaseguard.infrastructure.errors import ReleaseGuardError, SpecNotFoundError, SpecValidationError


class YamlReleaseSpecLoader(ReleaseSpecLoader):
    def load(self, source: Path | str) -> ReleaseSpecification:
        path = Path(source)
        if not path.is_file():
            raise SpecNotFoundError(f"Release spec not found: {path}")

        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ReleaseGuardError(f"Invalid YAML in {path}: {exc}") from exc

        if not isinstance(raw, dict):
            raise SpecValidationError(f"Release spec root must be a mapping: {path}")

        try:
            return ReleaseSpecification.model_validate(raw)
        except ValidationError as exc:
            raise SpecValidationError(f"Invalid release spec {path}: {exc}") from exc
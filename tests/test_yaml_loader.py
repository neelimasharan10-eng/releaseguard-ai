from pathlib import Path

import pytest

from releaseguard.infrastructure.errors import SpecNotFoundError, SpecValidationError
from releaseguard.infrastructure.yaml_specs import YamlReleaseSpecLoader

ROOT = Path(__file__).resolve().parents[1]


def test_load_minimal_example() -> None:
    loader = YamlReleaseSpecLoader()
    spec = loader.load(ROOT / "specs/examples/minimal-release.yaml")
    assert spec.release_id == "rg-demo-2025-12"
    assert len(spec.quality_gates) == 3


def test_missing_file() -> None:
    loader = YamlReleaseSpecLoader()
    with pytest.raises(SpecNotFoundError):
        loader.load(ROOT / "specs/examples/does-not-exist.yaml")


def test_invalid_yaml_structure(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("- not a mapping\n", encoding="utf-8")
    loader = YamlReleaseSpecLoader()
    with pytest.raises(SpecValidationError):
        loader.load(bad)
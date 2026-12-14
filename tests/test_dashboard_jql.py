from releaseguard.dashboard.jql import build_fix_version_jql


def test_jql_version_only() -> None:
    assert build_fix_version_jql("2025.12.0") == 'fixVersion = "2025.12.0"'


def test_jql_with_project() -> None:
    assert (
        build_fix_version_jql("2025.12.0", "proj")
        == 'fixVersion = "2025.12.0" AND project = PROJ'
    )


def test_jql_escapes_quotes() -> None:
    assert build_fix_version_jql('1.0 "beta"') == 'fixVersion = "1.0 \\"beta\\""'
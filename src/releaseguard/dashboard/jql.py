"""JQL helpers for read-only Jira searches."""


def build_fix_version_jql(version: str, project_key: str | None = None) -> str:
    """Build JQL for issues in a fix version, optionally scoped to a project."""
    escaped = version.replace("\\", "\\\\").replace('"', '\\"')
    clause = f'fixVersion = "{escaped}"'
    if project_key and project_key.strip():
        key = project_key.strip().upper()
        return f"{clause} AND project = {key}"
    return clause
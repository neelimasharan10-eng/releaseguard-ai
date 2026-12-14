"""Extract plain text from Atlassian Document Format (ADF) payloads."""

from __future__ import annotations

from typing import Any


def adf_to_plain_text(node: Any) -> str | None:
    """Best-effort plain text from an ADF document or string field."""
    if node is None:
        return None
    if isinstance(node, str):
        stripped = node.strip()
        return stripped if stripped else None
    if not isinstance(node, dict):
        return None

    parts: list[str] = []

    def walk(item: Any) -> None:
        if isinstance(item, dict):
            if item.get("type") == "text":
                text = item.get("text")
                if isinstance(text, str) and text:
                    parts.append(text)
            for child in item.get("content") or []:
                walk(child)
        elif isinstance(item, list):
            for child in item:
                walk(child)

    walk(node)
    combined = "".join(parts).strip()
    return combined if combined else None
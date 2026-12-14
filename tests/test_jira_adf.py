from releaseguard.infrastructure.jira.adf import adf_to_plain_text


def test_adf_to_plain_text_extracts_nested_text() -> None:
    doc = {
        "type": "doc",
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": "Hello "}, {"type": "text", "text": "world"}],
            }
        ],
    }
    assert adf_to_plain_text(doc) == "Hello world"


def test_adf_to_plain_text_none_for_empty() -> None:
    assert adf_to_plain_text(None) is None
    assert adf_to_plain_text({"type": "doc", "content": []}) is None
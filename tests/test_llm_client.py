import json

import pytest
from pydantic import BaseModel, ValidationError

from src import llm_client


class Concept(BaseModel):
    name: str
    attributes: list[str]


def test_structured_response(monkeypatch):
    def fake_chat(payload, timeout):
        assert payload["model"] == "qwen3:8b"
        assert payload["format"] == Concept.model_json_schema()
        assert payload["stream"] is False

        return {
            "done": True,
            "done_reason": "stop",
            "message": {
                "content": json.dumps({
                    "name": "Book",
                    "attributes": ["title", "author"],
                })
            },
        }

    monkeypatch.setattr(llm_client, "post_chat", fake_chat)

    result = llm_client.generate_structured(
        "Describe a book.",
        Concept,
    )

    assert result.name == "Book"
    assert result.attributes == ["title", "author"]


def test_invalid_response_rejected(monkeypatch):
    def fake_chat(payload, timeout):
        return {
            "done": True,
            "done_reason": "stop",
            "message": {
                "content": '{"name": "Book", "attributes": 123}'
            },
        }

    monkeypatch.setattr(llm_client, "post_chat", fake_chat)

    with pytest.raises(ValidationError):
        llm_client.generate_structured(
            "Describe a book.",
            Concept,
        )


def test_incomplete_response_rejected(monkeypatch):
    def fake_chat(payload, timeout):
        return {
            "done": True,
            "done_reason": "length",
            "message": {"content": ""},
        }

    monkeypatch.setattr(llm_client, "post_chat", fake_chat)

    with pytest.raises(RuntimeError, match="Incomplete"):
        llm_client.generate_structured(
            "Describe a book.",
            Concept,
        )
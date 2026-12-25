"""Exercise SDK serialization and response parsing without making a network request."""

import json

import httpx2
import pytest

from core.config import Config
from core.gemini_client import Gemini
from core.schemas import Answer
from core.security import UserError


def test_stateless_sdk_transport(monkeypatch):
    requests = []

    def respond(self, request, **kwargs):
        body = json.loads(request.content)
        requests.append(body)
        if request.url.path.endswith(":batchEmbedContents"):
            payload = {"embeddings": [{"values": [0, 1]}, {"values": [1, 0]}]}
        else:
            result = Answer(answer="Response from test transport", evidence=[])
            payload = {
                "id": "test-interaction",
                "status": "completed",
                "model": "gemini-3.1-flash-lite",
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": result.model_dump_json()}],
                    }
                ],
            }
        return httpx2.Response(200, json=payload, request=request)

    monkeypatch.setattr(httpx2.Client, "send", respond)
    monkeypatch.setattr("core.gemini_client.time.sleep", lambda _: None)
    ai = Gemini(Config(key="synthetic-test-token"), True)
    try:
        answer = ai.generate(Answer, "Answer securely.", {"input": "synthetic"})
        assert answer.answer == "Response from test transport"
        assert requests[0]["store"] is False
        assert requests[0]["model"] == "gemini-3.1-flash-lite"
        assert ai.embed(["First", "Second"], 2) == [[0, 1], [1, 0]]
        batch = requests[-1]["requests"]
        assert len(batch) == 2
        assert [item["content"]["parts"][0]["text"] for item in batch] == ["First", "Second"]
    finally:
        ai.client.close()


def test_sdk_timeout_message(monkeypatch):
    attempts = []

    def timeout(self, request, **kwargs):
        attempts.append(1)
        raise httpx2.ReadTimeout("test timeout", request=request)

    monkeypatch.setattr(httpx2.Client, "send", timeout)
    monkeypatch.setattr("core.gemini_client.time.sleep", lambda _: None)
    ai = Gemini(Config(key="synthetic-test-token"), True)
    try:
        with pytest.raises(UserError, match="timed out"):
            ai.generate(Answer, "Reply", {})
        assert len(attempts) == 2
        assert ai.active_model == ai.config.model
    finally:
        ai.client.close()

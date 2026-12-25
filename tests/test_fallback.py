import json
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
import pytest

from core.chunker import chunk
from core.citations import CitedRequest
from core.config import Config, load_config
from core.document_parser import parse
from core.gemini_client import GENERATION_TIMEOUT, PRIMARY_TIMEOUT, Gemini
from core.schemas import Answer
from core.security import UserError


def status_error(code):
    exc = RuntimeError("private response")
    exc.status_code = code
    return exc


@pytest.fixture
def ai(monkeypatch):
    monkeypatch.setattr("core.gemini_client.time.sleep", lambda _: None)
    client = Gemini(Config(key="synthetic-test-token"), True)
    monkeypatch.setattr(client.client.interactions, "create", Mock())
    yield client
    client.client.close()


GOOD = SimpleNamespace(output_text='{"answer":"yes","evidence":[]}')


def test_flash_lite_timeout_preserves_passage_lookup(ai):
    text = "Built Python APIs — cut response time by 30%."
    data = CitedRequest(chunk(parse("resume.txt", text.encode())))
    create = ai.client.interactions.create
    create.side_effect = [
        TimeoutError(),
        SimpleNamespace(output_text='{"answer":"Python","evidence":[{"passage_id":"R1.1"}]}'),
    ]
    answer = ai.generate(Answer, "Identify a skill.", data)
    first, second = [c.kwargs for c in create.call_args_list]
    assert first["model"] == "gemini-3.1-flash-lite"
    assert second["model"] == ai.active_model == "gemini-3.5-flash-lite"
    assert first["response_format"] == second["response_format"]
    assert json.loads(second["input"])["passages"][0]["passage_id"] == "R1.1"
    assert answer.evidence[0].quote == text


@pytest.mark.parametrize(
    "timeout", [status_error(504), status_error(408), httpx2.ReadTimeout("timeout")]
)
def test_switch_once_then_stay_on_validated_model(ai, timeout):
    create = ai.client.interactions.create
    create.side_effect = [timeout, GOOD, GOOD]
    updates = []
    ai.on_switch = updates.append
    ai.generate(Answer, "Answer", {"question": "synthetic"})
    ai.generate(Answer, "Follow up", {})
    first, second, third = [call.kwargs for call in create.call_args_list]
    assert first["model"] == ai.config.model
    assert second["model"] == third["model"] == ai.config.fallback
    assert first["timeout"] == PRIMARY_TIMEOUT and second["timeout"] == GENERATION_TIMEOUT
    for key in ("input", "system_instruction", "response_format", "store"):
        assert first[key] == second[key]
    assert not second["store"] and "generation_config" not in second
    assert len(updates) == 1
    assert ai.routing[ai.config.generation_models] == ai.config.fallback


@pytest.mark.parametrize("code", [400, 401, 403, 404, 429, 503])
def test_other_errors_do_not_change_models(ai, code):
    create = ai.client.interactions.create
    create.side_effect = status_error(code)
    with pytest.raises(UserError):
        ai.generate(Answer, "Answer", {})
    assert all(c.kwargs["model"] == ai.config.model for c in create.call_args_list)
    assert not ai.routing


def test_fallback_must_validate(ai):
    create = ai.client.interactions.create
    create.side_effect = [TimeoutError(), SimpleNamespace(output_text="invalid")]
    with pytest.raises(UserError, match="malformed"):
        ai.generate(Answer, "Answer", {})
    assert not ai.routing


def test_fallback_configuration(monkeypatch):
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "off")
    assert len(load_config().generation_models) == 1
    assert Config(fallback=Config.model).generation_models == (Config.model,)
    monkeypatch.delenv("GEMINI_FALLBACK_MODEL")
    assert (
        load_config({"GEMINI_FALLBACK_MODEL": "test-flash"}).generation_models[-1] == "test-flash"
    )


def test_embeds_do_not_switch(ai, monkeypatch):
    embed = Mock(side_effect=TimeoutError())
    monkeypatch.setattr(ai.client.models, "embed_content", embed)
    with pytest.raises(UserError, match="timed out"):
        ai.embed(["sample"], 768)
    assert embed.call_count == 3
    assert not ai.routing
    ai.client.interactions.create.assert_not_called()

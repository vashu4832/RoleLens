"""Synthetic provider responses exercise the same parser as live analysis."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.analyzer import assess
from core.chunker import chunk
from core.config import Config
from core.demo import example
from core.document_parser import parse
from core.extraction import job_profile
from core.gemini_client import Gemini
from core.schemas import AdditionalRequirements, Citation
from core.security import UserError


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setattr("core.gemini_client.time.sleep", lambda _: None)
    ai = Gemini(Config(key="test-only"), True)
    monkeypatch.setattr(ai.client.interactions, "create", Mock())
    yield ai
    ai.client.close()


def inputs(count):
    report = example()
    job = report.job.model_copy(
        update={
            "requirements": [
                report.job.requirements[0].model_copy(update={"skill": f"Skill {i}"})
                for i in range(count)
            ]
        }
    )
    index = Mock()
    index.search.return_value = [[report.index.chunks["R4"]]] * count
    row = report.rows[0][1].model_dump()
    row["evidence"] = [{"passage_id": "R4.1"}]
    return job, index, [dict(row, index=i) for i in range(count)]


def reply(*rows):
    return SimpleNamespace(output_text=json.dumps({"results": list(rows)}))


def requested(create):
    return [
        [r["index"] for r in json.loads(c.kwargs["input"])["context"]["requirements"]]
        for c in create.call_args_list
    ]


@pytest.mark.parametrize("problem", ["plan", "quality", "unknown", "empty", "duplicate", "omitted"])
def test_repair_only_invalid_row_in_second_batch(provider, problem):
    job, index, rows = inputs(13)
    bad = dict(rows[11])
    errors = [bad]
    if problem == "plan":
        bad.update(status="Partially Matched", practice=None)
    elif problem == "quality":
        bad.update(quality="None")
    elif problem == "unknown":
        bad.update(evidence=[{"passage_id": "J1.1"}])
    elif problem == "empty":
        bad.update(evidence=[])
    elif problem == "duplicate":
        errors.append(bad)
    else:
        errors.clear()
    create = provider.client.interactions.create
    create.side_effect = [reply(*rows[:10]), reply(rows[12], *errors, rows[10]), reply(rows[11])]
    result = assess(provider, job, index, lambda _: None)
    assert [j.index for _, j in result] == list(range(13))
    assert requested(create) == [list(range(10)), [10, 11, 12], [11]]
    assert all(j.evidence[0].chunk_id == "R4" for _, j in result)


def test_truncated_json_retried_in_smaller_batches(provider):
    job, index, rows = inputs(4)
    create = provider.client.interactions.create
    create.side_effect = [
        SimpleNamespace(output_text='{"results":['),
        reply(*rows[:2]),
        reply(*rows[2:]),
    ]
    assert len(assess(provider, job, index, lambda _: None)) == 4
    assert requested(create) == [[0, 1, 2, 3], [0, 1], [2, 3]]


def test_persistent_failure_does_not_generate_a_partial_score(provider):
    job, index, rows = inputs(2)
    create = provider.client.interactions.create
    create.side_effect = [reply(rows[0]), reply(), reply()]
    with pytest.raises(UserError, match="omitted"):
        assess(provider, job, index, lambda _: None)
    assert requested(create) == [[0, 1], [1], [1]]


def test_job_sections_separate_application_questions():
    text = (
        "Required Skills\n- Python\nEligibility\n- Degree\n"
        "Preferred Qualifications\n- Cloud\nApplication Question(s):\n- When can you start?"
    )
    doc = parse("job.txt", text.encode(), "Job description")
    assert [b.section for b in doc.blocks] == [
        "Required Skills",
        "Eligibility",
        "Preferred Qualifications",
        "Application Question(s)",
    ]


def test_uncovered_duties_rechecked_without_scoring_application_questions():
    text = (
        "Key Responsibilities\n- Document APIs.\nRequired Skills\n- Python\n"
        "Application Question(s):\n- When can you start?"
    )
    chunks = chunk(parse("job.txt", text.encode(), "Job description"))
    sample = example().job
    skill = sample.requirements[0].model_copy(
        update={"source": Citation(chunk_id="J2", quote="- Python")}
    )
    duty = sample.requirements[6].model_copy(
        update={"source": Citation(chunk_id="J1", quote="- Document APIs.")}
    )
    ai = Mock()
    ai.generate.side_effect = [
        sample.model_copy(update={"requirements": [skill]}),
        AdditionalRequirements(requirements=[duty, duty]),
    ]
    job = job_profile(ai, chunks)
    assert job.requirements == [skill, duty]
    first, second = [c.args[2] for c in ai.generate.call_args_list]
    assert set(first.refs) == {"J1.1", "J2.1"}
    assert set(second.refs) == {"J1.1"}


def test_application_questions_alone_do_not_trigger_scoring():
    chunks = chunk(
        parse("job.txt", b"Application Questions\n- When can you start?", "Job description")
    )
    ai = Mock()
    with pytest.raises(UserError, match="job duties"):
        job_profile(ai, chunks)
    ai.generate.assert_not_called()

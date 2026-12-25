from types import SimpleNamespace as Obj

import pytest
from pydantic import ValidationError

from core.demo import example
from core.schemas import JobProfile, Judgment
from core.scoring import WEIGHTS, gaps, ordered, score


@pytest.mark.parametrize(
    "status,result", [("Matched", 100), ("Partially Matched", 50), ("Not Evidenced", 0)]
)
def test_uniform(status, result):
    assert score([(Obj(importance=k), Obj(status=status)) for k in WEIGHTS]) == result


def test_weighted():
    rows = [
        (Obj(importance=k), Obj(status=s))
        for k, s in zip(WEIGHTS, ["Matched", "Partially Matched", "Not Evidenced", "Matched"])
    ]
    assert score(rows) == pytest.approx(750 / 11)
    assert gaps(rows)[0][0].importance == "Preferred"


def test_invalid_alignment():
    with pytest.raises(ValueError):
        ordered([1, 2], [Obj(index=1), Obj(index=1)])
    with pytest.raises(ValueError):
        score([])


@pytest.mark.parametrize(
    "change", [{"status": "Perfect"}, {"evidence": []}, {"quality": "None"}, {"index": -1}]
)
def test_classification(change):
    item = example().rows[0][1].model_dump()
    with pytest.raises(ValidationError):
        Judgment.model_validate(item | change)


def test_duplicate_requirement():
    job = example().job.model_dump()
    job["requirements"].append(job["requirements"][0])
    with pytest.raises(ValidationError):
        JobProfile.model_validate(job)

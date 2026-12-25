from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from core.demo import example
from core.embeddings import DIM, normalized
from core.extraction import verify
from core.retrieval import Index
from core.schemas import Citation
from core.security import UserError


def test_cosine():
    data = normalized([[1, 0], [1, 1], [-3, 0]], 3, 2)
    assert data @ data[0] == pytest.approx([1, 2**-0.5, -1])


@pytest.mark.parametrize(
    "items", [[[0, 0]], [[1, 2], [1, 2]], [[1]], [[float("nan"), 3]], [[float("inf"), 0]]]
)
def test_invalid(items):
    with pytest.raises(UserError):
        normalized(items, 1, 2)


def test_rank_reuse_metadata():
    ai = SimpleNamespace(config=SimpleNamespace(embedding="test"), embed=Mock())
    ai.embed.side_effect = [np.eye(2, DIM), np.eye(2, DIM)[1:]]
    chunks = list(example().index.chunks.values())[:2]
    cache = {}
    for _ in range(2):
        index = Index(chunks, ai, cache)
        hit = index.search(["skills?"], k=1)[0][0]
        assert hit == chunks[1]
        assert hit.source_filename == "sample.txt"
    assert ai.embed.call_count == 2
    assert ai.embed.call_args_list[0].args[0][0].startswith("title: Overview | text: ")
    assert ai.embed.call_args_list[1].args[0] == ["task: question answering | query: skills?"]


def test_fallback():
    ai = SimpleNamespace(config=SimpleNamespace(embedding="test"), embed=Mock(return_value=[]))
    index = Index(list(example().index.chunks.values()), ai, {})
    assert "Lexical" in index.warning
    assert "FastAPI" in index.search(["FastAPI"], "Resume")[0][0].original_text


def test_citation_checks_scope_and_text():
    chunks = list(example().index.chunks.values())
    verify([Citation(chunk_id="R1", quote="Alex Morgan")], chunks)
    for ref in [
        Citation(chunk_id="R2", quote="Alex Morgan"),
        Citation(chunk_id="R1", quote="Invented"),
    ]:
        with pytest.raises(UserError):
            verify([ref], chunks)

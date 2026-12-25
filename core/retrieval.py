import math
import re
from collections import Counter

from .embeddings import Embeddings
from .security import UserError


def tokens(text):
    return Counter(
        w
        for w in re.findall(r"[\w+#.]+", text.casefold())
        if w
        not in {
            "with",
            "does",
            "the",
            "candidate",
            "demonstrate",
            "in",
            "a",
            "of",
            "and",
            "to",
            "is",
            "for",
        }
    )


def lexical(query, chunk):
    left, right = tokens(query), tokens(chunk.section_name + " " + chunk.original_text)
    dot = sum(v * right[t] for t, v in left.items())
    return dot / (math.hypot(*left.values()) * math.hypot(*right.values()) or 1)


class Index:
    def __init__(self, chunks, ai=None, cache=None):
        self.chunks = {c.chunk_id: c for c in chunks}
        self.vectors = Embeddings(ai, cache if cache is not None else {}) if ai else None
        self.matrix = None
        self.warning = ""
        if ai:
            try:
                self.matrix = self.vectors.documents(chunks)
            except UserError as error:
                self.fallback(error)

    def fallback(self, error):
        self.matrix = None
        self.warning = (
            f"Lexical retrieval fallback · {error} Results use word overlap instead of embeddings."
        )

    def search(self, questions, kind=None, k=4):
        candidates = [
            (i, c)
            for i, c in enumerate(self.chunks.values())
            if not kind or c.document_type == kind
        ]
        if self.matrix is not None:
            try:
                scores = self.vectors.queries(questions) @ self.matrix.T
                return [
                    [c for i, c in sorted(candidates, key=lambda p: -row[p[0]])[:k]]
                    for row in scores
                ]
            except UserError as error:
                self.fallback(error)
        return [
            sorted([c for _, c in candidates], key=lambda c: -lexical(q, c))[:k] for q in questions
        ]


def context(chunks):
    return [
        {
            "chunk_id": c.chunk_id,
            "document": c.document_type,
            "section": c.section_name,
            "text": c.original_text,
        }
        for c in chunks
    ]

"""Gemini selects a passage. Only the application supplies quoted text and provenance."""

import json
import re

from .chunker import fragments
from .schemas import Citation
from .security import UserError


class CitationError(UserError):
    """The response referred to a passage it was not allowed to use."""


class CitedRequest:
    """Per-call map from generated IDs to contiguous, unmodified source passages."""

    def __init__(self, chunks, context=None, *, allowed=None):
        self.refs = {}
        self.payload = {"context": context or {}, "passages": []}
        for chunk in chunks:
            # Prefer lines and sentences. Long pasted paragraphs still get selectable spans.
            lines = re.split(r"\n+|(?<=[.!?])\s+(?=[A-Z0-9])", chunk.original_text)
            parts = (part for line in lines for part in fragments(line.strip(), 480))
            for n, text in enumerate(parts, 1):
                if allowed is not None and (chunk.chunk_id, text) not in allowed:
                    continue
                passage_id = f"{chunk.chunk_id}.{n}"
                self.refs[passage_id] = Citation(chunk_id=chunk.chunk_id, quote=text)
                self.payload["passages"].append(
                    {
                        "passage_id": passage_id,
                        "chunk_id": chunk.chunk_id,
                        "document": chunk.document_type,
                        "section": chunk.section_name,
                        "text": text,
                    }
                )

    def response_schema(self, schema):
        # Only change the wire format. Reports, exports and scoring keep typed Citations.
        spec = schema.model_json_schema()
        defs = spec["$defs"]
        definition = defs["Fact"] if "Fact" in defs else defs["Citation"]
        props = definition["properties"]
        del props["chunk_id"], props["quote"]
        props["passage_id"] = {"type": "string"}
        if 0 < len(self.refs) <= 200:
            props["passage_id"]["enum"] = list(self.refs)
        definition["required"] = list(props)
        return spec

    def _resolve(self, obj):
        # Reject attempts to bypass the selector by supplying a raw citation instead.
        if "chunk_id" in obj or "quote" in obj:
            raise CitationError("Gemini supplied a citation outside the passage list.")
        if "passage_id" in obj:
            key = obj.pop("passage_id")
            if not isinstance(key, str) or key not in self.refs:
                raise CitationError("Gemini selected an unknown source passage.")
            obj.update(self.refs[key].model_dump())
        return obj

    def parse(self, schema, raw):
        return schema.model_validate(json.loads(raw, object_hook=self._resolve))

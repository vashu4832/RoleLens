import re
from itertools import groupby

from .schemas import Chunk, Document
from .security import UserError


def fragments(text, limit):
    while len(text) > limit:
        cuts = [m.end() for m in re.finditer(r"\n|(?<=[.!?])\s+", text[:limit])]
        pos = cuts[-1] if cuts and cuts[-1] > limit // 2 else text.rfind(" ", limit // 2, limit)
        if pos < 1:
            pos = limit
        yield text[:pos].strip()
        text = text[pos:].strip()
    if text:
        yield text


def chunk(doc: Document, limit=1500):
    """~375 English tokens. Never carry overlap across a section or a page."""
    result = []
    prefix = "R" if doc.kind == "Resume" else "J"
    for (page, section), blocks in groupby(doc.blocks, key=lambda b: (b.page, b.section)):

        def emit(text, page=page, section=section):
            result.append(
                Chunk(
                    chunk_id=f"{prefix}{len(result) + 1}",
                    document_type=doc.kind,
                    source_filename=doc.name,
                    page_number=page,
                    section_name=section,
                    original_text=text,
                )
            )

        current = ""
        for block in blocks:
            for part in fragments(block.text, limit):
                if current and len(current) + len(part) + 2 > limit:
                    emit(current)
                    last = current.splitlines()[-1]
                    current = (
                        last if len(last) <= 160 and len(last) + len(part) + 2 <= limit else ""
                    )
                current = (current + "\n\n" + part).strip()
        if current:
            emit(current)
    if len(result) > 100:
        raise UserError("This document has too many sections. Simplify the formatting and retry.")
    return result

from io import BytesIO
from zipfile import ZipFile

import pymupdf
import pytest
from docx import Document

from core.chunker import chunk
from core.document_parser import LIMIT, parse
from core.security import UserError


def make_pdf(*pages):
    with pymupdf.open() as file:
        for content in pages:
            page = file.new_page()
            if content:
                page.insert_text((50, 60), content)
        return file.tobytes()


def make_docx():
    file = Document()
    file.add_heading("Experience", level=1)
    file.add_paragraph("Wrote an integration test.")
    row = file.add_table(rows=1, cols=2).rows[0]
    row.cells[0].text = "PostgreSQL"
    row.cells[1].text = "Python"
    buf = BytesIO()
    file.save(buf)
    return buf.getvalue()


def test_pdf():
    doc = parse(
        "resume.PDF",
        make_pdf("Projects\nBuilt a route planner for field trips.", "Wrote integration tests."),
    )
    chunks = chunk(doc)
    assert [c.page_number for c in chunks] == [1, 2]
    assert chunks[1].section_name == "Projects"
    assert chunks[0].original_text.startswith("Built")


def test_scan():
    with pytest.raises(UserError, match="scanned"):
        parse("scan.pdf", make_pdf(""))


def test_word():
    doc = parse("resume.docx", make_docx())
    assert doc.blocks[0].section == "Experience"
    assert "PostgreSQL | Python" in doc.blocks[1].text
    assert doc.layout_flags
    assert doc.blocks[1].page is None


def test_macro_rejected():
    buf = BytesIO(make_docx())
    with ZipFile(buf, mode="a") as archive:
        archive.writestr("word/vbaProject.bin", b"dummy")
    with pytest.raises(UserError, match="macros"):
        parse("macro.docx", buf.getvalue())


def test_text_and_chunks():
    raw = "\ufeffSummary\nDéveloppeur\n\nSkills: Python\nProjects\n" + ("Built a site. " * 300)
    doc = parse("input.txt", raw.encode(), "Job description")
    chunks = chunk(doc)
    assert chunks[0].original_text == "Développeur"
    assert chunks[1].original_text == "Python"
    assert chunks[1].section_name == "Skills"
    assert len(chunks) > 3
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    assert all(
        c.source_filename == "input.txt"
        and c.document_type == "Job description"
        and len(c.original_text) <= 1500
        and c.page_number is None
        for c in chunks
    )


@pytest.mark.parametrize(
    "file,raw",
    [
        ("x.txt", b""),
        ("x.txt", b" \n"),
        ("x.txt", b"\xff"),
        ("x.txt", b"\x00junk"),
        ("x.txt", b"%PDF-fake"),
        ("x.pdf", b"bad"),
        ("x.pdf", b"%PDF-bad"),
        ("x.docx", b"bad"),
        ("x.doc", b"hello"),
        ("x.exe", b"test"),
        ("x.txt", b"a" * 60001),
        ("x.txt", b"x" * (LIMIT + 1)),
    ],
)
def test_invalid(file, raw):
    with pytest.raises(UserError):
        parse(file, raw)

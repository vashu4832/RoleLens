from io import BytesIO

import pymupdf
from docx import Document

from core.demo import example
from core.report_generator import csv_export, docx_export, pdf_export


def test_export_roundtrip():
    report = example()
    edits = {0: "Revised profile <verified> & edited"}
    with pymupdf.open(stream=pdf_export(report, edits), filetype="pdf") as pdf:
        text = " ".join(p.get_text() for p in pdf)
        assert "SYNTHETIC DEMO" in text and "Skill-gap roadmap" in text
        assert (
            "Revised profile" in text and "Docker" in text and "Resume Evidence Alignment" in text
        )
        assert "Alex Morgan" not in text
    assert edits[0] in [p.text for p in Document(BytesIO(docx_export(report, edits))).paragraphs]
    report.rows[0][0].skill = "=1+1"
    data = csv_export(report).decode("utf-8-sig")
    assert "'=1+1" in data and "Resume · Experience" in data and "Job description" in data

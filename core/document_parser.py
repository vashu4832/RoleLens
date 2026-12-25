import itertools
import re
import threading
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from .schemas import Block, Document
from .security import UserError, clean

LIMIT = 10 * 1024 * 1024
MAX_TEXT = 60000
PDF_LOCK = threading.Lock()
SECTIONS = re.compile(
    r"^(?:(?:professional|technical|relevant|work|employment|career|personal|key|core|required|preferred|"
    r"academic|job|minimum|additional|selected|project|desired|volunteer|essential|your|soft) )?"
    r"(?:summary|profile|objective|skills?(?: & technologies)?|competencies|experience|history|internships?|"
    r"projects?|education|certifications?|achievements?|awards?|languages|tools|publications|responsibilities|"
    r"requirements?|qualifications?|eligibility|application questions?|application question\(s\)|"
    r"benefits|about (?:us|the role|me)|what you.ll do|nice to have|preferred|must have)$",
    re.IGNORECASE,
)


def pdf(data, flags):
    import pymupdf

    if not data.startswith(b"%PDF-"):
        raise UserError("The file is not a valid PDF. Export it again as a text PDF.")
    with PDF_LOCK, pymupdf.open(stream=data, filetype="pdf") as doc:
        if doc.needs_pass:
            raise UserError("Unlock this PDF before uploading it.")
        if doc.page_count > 30:
            raise UserError("Use a shorter PDF of up to 30 pages.")
        for number, page in enumerate(doc, 1):
            items = [b for b in page.get_text("blocks", sort=True) if b[6] == 0]
            if len(items) > 1 and any(
                abs(a[1] - b[1]) < 4 and a[2] < b[0] for a, b in itertools.pairwise(items)
            ):
                flags.add("Side-by-side PDF blocks may change reading order.")
            for item in items:
                yield item[4], number, False


def word(data, flags):
    from docx import Document as Word
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    with ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        if (
            len(entries) > 500
            or sum(e.file_size for e in entries) > 40 * 1024 * 1024
            or "word/document.xml" not in archive.namelist()
            or any(e.flag_bits & 1 or e.filename.lower().endswith(".bin") for e in entries)
        ):
            raise UserError("Use a standard DOCX without encryption, embedded objects or macros.")
        types = archive.read("[Content_Types].xml").lower()
        if b"macroenabled" in types or b"wordprocessingml.document.main+xml" not in types:
            raise UserError("Export the document as a macro-free DOCX.")
    doc = Word(BytesIO(data))
    for item in doc.iter_inner_content():
        if isinstance(item, Paragraph):
            yield item.text, None, bool(item.style and item.style.name.startswith("Heading"))
        elif isinstance(item, Table):
            flags.add("Check table reading order in a plain-text copy.")
            for row in item.rows:
                yield (
                    " | ".join(dict.fromkeys(c.text for c in row.cells if c.text.strip())),
                    None,
                    False,
                )


def parse(name: str, data: bytes, kind="Resume") -> Document:
    suffix = Path(name).suffix.lower()
    if suffix not in {".pdf", ".txt", ".docx"}:
        raise UserError("Choose a PDF, DOCX or UTF-8 TXT file.")
    if len(data) > LIMIT:
        raise UserError("Each file must be 10 MB or smaller.")
    if not data:
        raise UserError("This file is empty.")
    flags = set()
    try:
        if suffix == ".pdf":
            items = pdf(data, flags)
        elif suffix == ".docx":
            items = word(data, flags)
        else:
            text = data.decode("utf-8-sig")
            if text.lstrip().startswith(("%PDF-", "PK\x03\x04", "{\\rtf")) or re.search(
                r"[\x00-\x08\x0e-\x1f]", text
            ):
                raise UserError("This file contains binary data. Supply plain UTF-8 text.")
            items = [(text, None, False)]
        section = "Overview"
        blocks = []
        length = 0
        lines = []

        def flush(page, section):
            if lines:
                blocks.append(Block(text="\n".join(lines), page=page, section=section))
                lines.clear()

        for raw, page, heading in items:
            for line in raw.splitlines():
                line = clean(line)
                length += len(line)
                if length > MAX_TEXT:
                    raise UserError(f"Use a shorter document with at most {MAX_TEXT:,} characters.")
                left, sep, right = line.partition(":")
                title = left.strip()
                if (heading and len(line) < 70) or SECTIONS.fullmatch(title):
                    flush(page, section)
                    section = title if sep or not heading else line
                    if section.isupper():
                        section = section.title()
                    line = right.strip() if sep else ""
                if not line or line.startswith(("•", "- ", "▪")):
                    flush(page, section)
                if line:
                    lines.append(line)
            flush(page, section)
        readable = sum(c.isalnum() for b in blocks for c in b.text)
        if suffix == ".pdf" and readable < 25:
            raise UserError(
                "This PDF may be scanned. RoleLens needs a text-readable document. Run OCR first or upload DOCX or TXT."
            )
        if not readable:
            raise UserError("No readable content found. Check the document and try again.")
        return Document(name=Path(name).name, kind=kind, blocks=blocks, layout_flags=sorted(flags))
    except UnicodeDecodeError:
        raise UserError("Save this text file using UTF-8 encoding.") from None
    except UserError:
        raise
    except Exception:  # noqa: BLE001 - parser errors can include private document text.
        raise UserError(
            f"Could not read this {suffix[1:].upper()} file. Check for corruption and export a fresh copy."
        ) from None

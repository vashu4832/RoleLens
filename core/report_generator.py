import re
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd
from docx import Document
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from .scoring import COVERAGE, DISCLAIMER, WEIGHTS, counts, gaps
from .security import clean, safe_cell


class CoverageBar(Flowable):
    """Number of requirements in each evidence class, in the same order as the legend."""

    def __init__(self, tally):
        super().__init__()
        self.tally = tally
        self.height = 20

    def wrap(self, availWidth, availHeight):
        self.width = availWidth
        return self.width, self.height

    def draw(self):
        x = 0
        total = sum(self.tally.values())
        for status, color in zip(COVERAGE, ["#205C48", "#DBAD55", "#C17B67"], strict=True):
            width = self.width * self.tally[status] / total
            if width:
                self.canv.setFillColor(HexColor(color))
                self.canv.rect(x, 7, width, 8, fill=1, stroke=0)
            x += width


def redact(value):
    text = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email removed]", str(value))
    return re.sub(r"(?<!\w)\+?\d[\d ()-]{8,}\d(?!\w)", "[phone removed]", text)


def csv_export(report):
    records = []
    for r, j in report.rows:
        item = {
            "Skill": r.skill,
            "Category": r.category,
            "Importance": r.importance,
            "Status": j.status,
            "Weight": str(WEIGHTS[r.importance]),
            "Coverage": str(COVERAGE[j.status]),
            "Job requirement": r.source.quote,
            "JD source": report.source(r.source),
            "Evidence": " | ".join(e.quote for e in j.evidence),
            "Source": " | ".join(report.source(e) for e in j.evidence),
            "Quality": j.quality,
            "Confidence": j.confidence,
            "Explanation": j.explanation,
            "Next action": j.next_action,
            "Analysis": "Synthetic example" if report.demo else "Submitted documents",
        }
        records.append({k: safe_cell(redact(v)) for k, v in item.items()})
    return pd.DataFrame(records).to_csv(index=False).encode("utf-8-sig")


def docx_export(report, edits):
    doc = Document()
    doc.add_heading("RoleLens  /  Resume edits", 0)
    if report.demo:
        doc.add_paragraph("Illustrative demo · synthetic documents")
    doc.add_paragraph(clean(report.title))
    for i, rewrite in enumerate(report.guide.rewrites):
        doc.add_heading(clean(rewrite.focus), level=1)
        doc.add_paragraph(clean(edits.get(i, rewrite.suggestion)))
    out = BytesIO()
    doc.save(out)
    return out.getvalue()


def pdf_export(report, edits):
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=46,
        rightMargin=46,
        topMargin=80,
        bottomMargin=56,
        title="RoleLens | Evidence alignment",
        author="RoleLens",
    )
    for label, file in (("Body", "Vera.ttf"), ("Strong", "VeraBd.ttf")):
        if label not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(label, file))
    green, ink, muted = "#205C48", "#17201B", "#56665F"
    story = []

    def line(text, size=10, color=ink, bold=False, space=5, keep=False):
        style = ParagraphStyle(
            "body",
            fontName="Strong" if bold else "Body",
            fontSize=size,
            leading=size * 1.43,
            textColor=HexColor(color),
            spaceAfter=space,
            keepWithNext=keep,
        )
        story.append(Paragraph(escape(clean(redact(text))).replace("\n", "<br/>"), style))

    def heading(title):
        story.append(Spacer(1, 10))
        line(title, 14, green, True, 7, True)

    def frame(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(HexColor(green))
        canvas.roundRect(46, A4[1] - 55, 23, 23, 5, fill=1, stroke=0)
        canvas.setFillColor(HexColor("#D7F36B"))
        canvas.circle(57.5, A4[1] - 43.5, 6, fill=1, stroke=0)
        canvas.setFillColor(HexColor(ink))
        canvas.setFont("Strong", 14)
        canvas.drawString(78, A4[1] - 49, "RoleLens")
        canvas.setFont("Body", 8)
        canvas.drawRightString(
            A4[0] - 46, A4[1] - 47, "SYNTHETIC DEMO" if report.demo else "CAREER INTELLIGENCE"
        )
        canvas.setFillColor(HexColor(muted))
        canvas.drawString(46, 30, "Clarity before you apply.")
        canvas.drawRightString(A4[0] - 46, 30, f"EVIDENCE REPORT    /    {doc.page:02}")
        canvas.restoreState()

    guide = report.guide
    line(report.title, 21, ink, True)
    line(
        " · ".join(
            filter(
                None, [report.job.level, report.job.minimum_experience, *report.job.deliverables]
            )
        ),
        10,
        muted,
    )
    line(f"{report.score:.1f} / 100", 32, green, True)
    line("Resume Evidence Alignment", 12, ink, True)
    line(DISCLAIMER, 9, muted)
    if report.index.warning:
        line("Retrieval used lexical fallback.", 9, "#965C1F")
    tally = counts(report.rows)
    story.append(CoverageBar(tally))
    line("    /    ".join(f"{tally[k]} {k}" for k in COVERAGE), 10, green, True)
    heading("Candidate profile")
    profile = report.resume.items("Summary") or report.resume.items(
        "Skill", "Project", "Experience"
    )
    line(" · ".join(profile[:3]) or "No profile summary supplied.")
    for status in COVERAGE:
        line(
            status
            + "    /    "
            + (", ".join(r.skill for r, j in report.rows if j.status == status) or "None")
        )
    heading("Strongest qualifications")
    for item in guide.strengths or ["No specific strengths verified."]:
        line(item)
    heading("Recommended next steps")
    for item in guide.improvements:
        line(item)
    priority = gaps(report.rows)[:3]
    if priority:
        heading("Priority gaps")
        for req, judgment in priority:
            line(f"{req.skill}    /    {judgment.next_action}")
    story.append(PageBreak())
    line("Evidence by requirement", 21, ink, True)
    line(
        "100 × weighted coverage / total weight. Full credit for a match, half for partial, zero without evidence.",
        9,
        muted,
    )
    for r, j in report.rows:
        start = len(story)
        heading(r.skill + "  /  " + j.status)
        line(
            f"{r.importance} · Weight {WEIGHTS[r.importance]} · {j.quality} evidence · {j.confidence} confidence",
            9,
            muted,
        )
        for ref in [r.source, *j.evidence]:
            line(f"{report.source(ref)}    /    {ref.quote}", 9, green)
        if not j.evidence:
            line("No supporting resume evidence found.", 9, "#965C1F")
        line(j.explanation)
        line(j.next_action, 10, ink, True)
        story.append(HRFlowable(width="100%", color=HexColor("#DFE5DE")))
        story[start:] = [KeepTogether(story[start:])]
    story.append(PageBreak())
    line("Resume workshop", 21, ink, True)
    for i, rw in enumerate(guide.rewrites):
        start = len(story)
        heading(rw.focus)
        line("Original · " + rw.original.quote, 9, muted)
        line(edits.get(i, rw.suggestion), 10, green, True)
        line(rw.reason)
        story[start:] = [KeepTogether(story[start:])]
    heading("ATS readability checklist")
    for title, ok, detail in report.checks:
        line(f"{'Pass' if ok else 'Review'} · {title}    /    {detail}")
    heading("Interview preparation")
    for item in guide.interview:
        line(item)
    story.append(PageBreak())
    line("Skill-gap roadmap", 21, ink, True)
    for r, j in gaps(report.rows):
        start = len(story)
        heading(r.skill + "  /  " + r.importance)
        p = j.practice
        line(j.explanation, 9, muted, space=3)
        for item in [
            "Learn · " + p.learn,
            "Project · " + p.project,
            "Steps · " + p.sequence,
            "Milestone · " + p.milestone,
        ]:
            line(item, 9, space=3)
        story[start:] = [KeepTogether(story[start:])]
    for name, actions in [("First 7 days", guide.seven_days), ("30-day plan", guide.thirty_days)]:
        start = len(story)
        heading(name)
        for item in actions:
            line(item, 9, space=3)
        story[start:] = [KeepTogether(story[start:])]
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return buf.getvalue()

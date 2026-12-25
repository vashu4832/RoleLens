import streamlit as st

from core.scoring import COVERAGE, WEIGHTS, gaps
from ui.components import current, label, line, list_lines, source, status, title

PRIORITY = {
    "Must Have": "Immediate",
    "Preferred": "High priority",
    "Responsibilities": "Medium priority",
    "Nice to Have": "Optional",
}


def evidence(report, rows):
    for r, j in rows:
        with st.expander(label(f"{r.skill}  ·  {j.status}")):
            st.html(status(j.status))
            weight = WEIGHTS[r.importance]
            line(
                f"{r.category} · {r.importance} · {weight * COVERAGE[j.status]:g} / {weight} points",
                "note",
            )
            source(report, r.source)
            for ref in j.evidence:
                source(report, ref)
            if not j.evidence:
                line("No supporting resume evidence found.", "note")
            line(j.explanation)
            line(f"Evidence quality · {j.quality}    /    Confidence · {j.confidence}", "note")
            line("Next action", "label")
            line(j.next_action)


def roadmap(report):
    missing = gaps(report.rows)
    if not missing:
        line("All requirements have evidence. Use the practice plan to rehearse examples.")
    for r, j in missing:
        with st.expander(label(PRIORITY[r.importance] + "  ·  " + r.skill)):
            line(j.explanation)
            for ref in j.evidence:
                source(report, ref)
            if not j.evidence:
                line("No current resume evidence.", "note")
            p = j.practice
            for name, text in [
                ("Learn", p.learn),
                ("Practice project", p.project),
                ("Sequence", p.sequence),
                ("Milestone", p.milestone),
            ]:
                line(name, "label")
                line(text)
    for name, actions in [
        ("First 7 days", report.guide.seven_days),
        ("30-day plan", report.guide.thirty_days),
    ]:
        st.subheader(name)
        list_lines(actions)


def skills():
    report = current()
    title("Skills Intelligence", report.title)
    initial = (
        "Learning roadmap" if st.session_state.pop("open_roadmap", False) else "Skills comparison"
    )
    details, plan = st.tabs(["Skills comparison", "Learning roadmap"], default=initial)
    with details:
        col1, col2 = st.columns(2)
        select = col1.selectbox("Evidence", ["All statuses", *COVERAGE, "Transferable"])
        category = col2.selectbox(
            "Skill group", ["All categories", *sorted({r.category for r, _ in report.rows})]
        )
        rows = [
            (r, j)
            for r, j in report.rows
            if select in ("All statuses", j.status, j.quality)
            and category in ("All categories", r.category)
        ]
        line(f"{len(rows)} of {len(report.rows)} requirements", "note")
        evidence(report, rows)
    with plan:
        roadmap(report)

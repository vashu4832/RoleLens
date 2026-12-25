import streamlit as st

from core.report_generator import docx_export
from ui.components import current, line, list_lines, source, title


def resume_coach():
    report = current()
    state = st.session_state
    title("Resume Coach", report.title, "Preparation")
    edits, readability = st.tabs(["Rewrite workshop", "ATS readability"])
    with edits:
        list_lines(report.guide.improvements)
        line(
            "Edit before downloading. Check every claim and use only measurements you can verify.",
            "banner",
        )
        for i, rw in enumerate(report.guide.rewrites):
            st.divider()
            line(rw.focus, "label")
            source(report, rw.original)
            key = f"edit-{state.version}-{i}"
            if key not in state:
                state[key] = state.edits.get(i, rw.suggestion)
            state.edits[i] = st.text_area("Suggested rewrite", key=key, height=110, max_chars=3000)
            line(rw.reason, "note")
        if report.guide.rewrites:
            st.download_button(
                "Download edited suggestions",
                docx_export(report, state.edits),
                "RoleLens-edits.docx",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                icon=":material/download:",
                type="primary",
                on_click="ignore",
            )
        else:
            line("No verifiable passages to rewrite. Add a summary or a concrete project example.")
    with readability:
        line(
            "These checks cover extracted text and basic layout risks. ATS products differ.", "note"
        )
        for name, ok, detail in report.checks:
            st.divider()
            line(("Pass" if ok else "Review") + " · " + name, "label")
            line(detail)

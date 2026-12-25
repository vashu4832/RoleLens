import plotly.graph_objects as graph
import streamlit as st

from core.report_generator import csv_export, pdf_export
from core.scoring import COVERAGE, DISCLAIMER, WEIGHTS, counts, gaps
from ui.components import current, go, line, list_lines, status, title

from .skills import evidence


def summary(report):
    tally = counts(report.rows)
    stats = "".join(f"<div><strong>{tally[s]}</strong>{status(s)}</div>" for s in COVERAGE)
    with st.container(key="scorebox"):
        st.html(f"""<div class="rl-score"><div class="rl-dial" style="background:conic-gradient(#dcfa82 {report.score}%,#46725f 0)">
        <div><b>{report.score:.1f}</b>out of 100</div></div><div><h2>Resume Evidence Alignment</h2>
        <div class="rl-stats">{stats}</div></div></div>""")
        line(DISCLAIMER, "note")
    with st.expander("How is this calculated?"):
        line(
            "100 × total earned points ÷ total available points. A match earns full credit, a partial match earns half and a requirement without evidence earns zero."
        )
        line(" · ".join(f"{k} × {v}" for k, v in WEIGHTS.items()), "note")
        line("Inspect each contribution in the Requirement evidence tab.")


def chart(rows):
    groups = {k: counts([(r, j) for r, j in rows if r.importance == k]) for k in WEIGHTS}
    names = [g for g in groups if groups[g]]
    fig = graph.Figure()
    for key, color in zip(COVERAGE, ["#205c48", "#dbad55", "#c17b67"]):
        values = [groups[g][key] for g in names]
        fig.add_bar(
            name=key,
            x=values,
            y=names,
            orientation="h",
            marker_color=color,
            text=[str(v) if v else "" for v in values],
            textposition="inside",
            insidetextanchor="middle",
            hovertemplate="%{y} · %{x}<extra>" + key + "</extra>",
        )
    fig.update_layout(
        barmode="stack",
        bargap=0.45,
        height=120 + 45 * len(names),
        legend={"orientation": "h", "traceorder": "normal", "y": -0.12, "x": 0, "font_size": 11},
        margin={"l": 115, "r": 0, "b": 10, "t": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#17201B"},
        yaxis={
            "autorange": "reversed",
            "fixedrange": True,
            "showticklabels": True,
            "ticklabelstandoff": 8,
        },
        xaxis={"visible": False, "fixedrange": True},
    )
    st.plotly_chart(fig, config={"displayModeBar": False}, theme=None, width="stretch")


def results():
    report = current()
    title("Analysis Results", report.title)
    summary(report)
    overview, details, profiles = st.tabs(["Overview", "Requirement evidence", "Document profiles"])
    with overview:
        with st.container(key="breakdown"):
            st.subheader("Coverage by priority")
            chart(report.rows)
        a, b = st.columns(2, gap="small")
        with a, st.container(key="strong"):
            st.subheader("Strongest matches")
            strongest = [
                r.skill
                for r, j in sorted(report.rows, key=lambda p: -WEIGHTS[p[0].importance])
                if j.status == "Matched"
            ]
            line(" · ".join(strongest[:6]) or "No full matches found.")
            list_lines(report.guide.strengths)
        with b, st.container(key="gaps"):
            st.subheader("Priority gaps")
            missing = gaps(report.rows)
            for r, j in missing[:4]:
                line(r.skill + " · " + r.importance, "label")
                line(j.next_action)
            if not missing:
                line("No gaps identified.")
            if st.button(
                "View learning roadmap", icon=":material/arrow_forward:", icon_position="right"
            ):
                st.session_state.open_roadmap = True
                go("skills")
        st.subheader("Recommended actions")
        list_lines(report.guide.improvements)
    with details:
        evidence(report, report.rows)
    with profiles:
        st.subheader("Resume")
        for f in report.resume.facts:
            if f.kind != "Contact":
                line(f.kind + " · " + report.source(f), "label")
                line(f.quote)
        st.subheader("Target job")
        for key, value in report.job.model_dump(exclude={"requirements"}).items():
            if value:
                line(key.replace("_", " "), "label")
                line(" · ".join(value) if isinstance(value, list) else value)
    st.divider()
    with st.container(horizontal=True):
        st.download_button(
            "Download PDF report",
            pdf_export(report, st.session_state.edits),
            "RoleLens-report.pdf",
            "application/pdf",
            icon=":material/download:",
            type="primary",
            on_click="ignore",
        )
        st.download_button(
            "Skills CSV",
            csv_export(report),
            "RoleLens-skills.csv",
            "text/csv",
            icon=":material/table_chart:",
            on_click="ignore",
        )

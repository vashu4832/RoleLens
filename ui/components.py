import re
from html import escape

import streamlit as st

from core.security import UserError


def line(value, style="line"):
    st.html(f'<div class="rl-{style}">{escape(str(value))}</div>')


def label(text):
    return re.sub(r"([\\`*_{}\[\]()#+.!|<>~$:])", r"\\\1", str(text))


def title(name, subtitle, section="Workspace"):
    st.html(
        f'<div class="rl-page"><div class="rl-kicker">{escape(section)}</div>'
        f"<h1>{escape(name)}</h1><p>{escape(subtitle)}</p></div>"
    )


def source(report, ref):
    st.html(
        f'<div class="rl-quote">{escape(ref.quote)}<small>{escape(report.source(ref))}</small></div>'
    )


def status(value):
    cls = {"Matched": "match", "Partially Matched": "partial", "Not Evidenced": "gap"}[value]
    return f'<span class="rl-status rl-{cls}">{escape(value)}</span>'


def list_lines(items):
    for item in items:
        line("•  " + item)


def activate(report, identity):
    state = st.session_state
    state.report = report
    state.identity = identity
    state.edits = {}
    state.history = []
    state.practice = {}
    state.questions = None
    state.version = state.get("version", 0) + 1


def demo():
    from core.demo import example

    if st.session_state.get("identity") != "demo":
        activate(example(), "demo")
    go("results")


def go(key):
    st.switch_page(st.session_state.pages[key])


def current():
    report = st.session_state.get("report")
    if not report:
        title(
            "Start with an analysis", "Compare your resume with a target role to unlock this view."
        )
        if st.button("New Analysis", icon=":material/add:", type="primary"):
            go("workspace")
        if st.button("Explore demo", icon=":material/visibility:"):
            demo()
        st.stop()
    if report.demo:
        line(
            "Illustrative demo  ·  Synthetic documents and sample results. No Gemini requests.",
            "banner",
        )
    else:
        if report.index.warning:
            st.warning(report.index.warning)
    return report


def run_action(action, message=None):
    try:
        if not message:
            return action()
        with st.spinner(message):
            return action()
    except UserError as exc:
        st.error(str(exc))
    except Exception:  # noqa: BLE001 - never surface private data from unexpected failures.
        st.error("Could not complete this request. Check your connection and server configuration.")
    return None


def notice():
    st.html("""<div class="rl-fine">The Gemini API Free Tier may use submitted content to improve Google’s products.
    Keep personal, sensitive and confidential data off the Free Tier. For sensitive resumes, review
    <a href="https://aistudio.google.com/docs/terms" target="_blank" rel="noopener">Google’s terms</a>
    and consider the <a href="https://aistudio.google.com/docs/pricing" target="_blank" rel="noopener">Paid Tier</a>,
    where content isn’t used for product improvement. Clearing this session can’t erase data already sent to Google.</div>""")

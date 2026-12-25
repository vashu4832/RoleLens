import streamlit as st

from core.chat import ask
from ui.components import current, line, run_action, source, title


def chat():
    report = current()
    history = st.session_state.history
    title(
        "Ask RoleLens",
        "Explore your evidence, skill gaps and interview preparation.",
        "Preparation",
    )
    prompt = None
    if not history:
        for example in [
            "Which project is most relevant?",
            "What am I missing?",
            "Which skills match this role?",
        ]:
            if st.button(example, icon=":material/arrow_outward:"):
                prompt = example
    for question, answer in history:
        with st.chat_message("user", avatar=":material/person:"):
            line(question)
        with st.chat_message("assistant", avatar=":material/center_focus_strong:"):
            line(answer.answer)
            if answer.evidence:
                with st.expander("Document sources"):
                    for ref in answer.evidence:
                        source(report, ref)
    query = st.chat_input("Ask about your resume or this role…", max_chars=1500) or prompt
    if query and query.strip():
        answer = run_action(
            lambda: ask(report, query.strip(), history), "Checking document evidence…"
        )
        if answer:
            history.append((query, answer))
            st.rerun()

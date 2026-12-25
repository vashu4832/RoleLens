import streamlit as st

from core.interview import evaluate, questions
from ui.components import current, line, list_lines, run_action, title


def interview():
    report = current()
    state = st.session_state
    title("Interview Studio", report.title, "Preparation")
    if not state.questions:
        st.subheader("Prepare your examples")
        list_lines(report.guide.interview)
        if st.button("Create practice set", type="primary", icon=":material/mic:"):
            state.questions = run_action(lambda: questions(report), "Building your practice set…")
            if state.questions:
                st.rerun()
        return
    items = state.questions.questions
    i = st.selectbox(
        "Practice question",
        range(len(items)),
        key=f"question-{state.version}",
        format_func=lambda n: f"{n + 1:02}  /  {items[n].category}  ·  {items[n].skill}",
    )
    q = items[i]
    line(f"{q.category}  /  {q.difficulty}  /  {q.skill}", "label")
    line(q.question)
    with st.expander("Why this question?"):
        line(q.reason)
        line("Expected components", "label")
        list_lines(q.components)
        line(q.framework)
        for key in q.sources:
            c = report.index.chunks[key]
            line(c.source, "label")
            line(c.original_text, "quote")
    old, review = state.practice.get(i, ("", None))
    key = f"answer-{state.version}-{i}"
    if key not in state:
        state[key] = old
    answer = st.text_area("Your answer", key=key, height=160, max_chars=5000)
    if st.button("Review my answer", type="primary", disabled=not answer.strip()):
        review = run_action(lambda: evaluate(report, q, answer), "Reviewing your answer…")
        state.practice[i] = (answer, review)
    elif old != answer:
        state.practice[i] = (answer, None)
        review = None
    if review:
        st.subheader("Practice feedback")
        for key, value in review.model_dump().items():
            line(key.replace("_", " "), "label")
            line(value)

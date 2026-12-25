from pathlib import Path

import streamlit as st

from core.analyzer import analyze
from core.document_parser import parse
from core.security import UserError, fingerprint
from ui.art import HERO, PROCESSING, doc_title
from ui.components import activate, demo, go, line, run_action


def remember_paste(key):
    st.session_state.draft = st.session_state[key]


def retry(identity):
    st.session_state.retry_identity = identity


def document(job=False):
    state = st.session_state
    slot = "job" if job else "resume"
    kind = "Job description" if job else "Resume"
    state.setdefault("docs", {})
    state.setdefault("revision", {"job": 0, "resume": 0})
    rev = f"{slot}-{state.get('epoch', 'start')}-{state.revision[slot]}"
    paste = job and state.get("paste", True)
    with st.container(
        key=slot + "Header", horizontal=True, vertical_alignment="center", gap="xsmall"
    ):
        st.html(doc_title(job), width="stretch")
        if job and st.button(
            "Upload PDF" if paste else "Paste text",
            key="uploadJob" if paste else "pasteButton",
            icon=":material/upload_file:" if paste else ":material/notes:",
            type="tertiary",
        ):
            state.paste = not paste
            st.rerun()

    saved = state.docs.get(slot)
    if saved and not paste:
        doc, _, size = saved
        with st.container(key=slot + "Loaded", gap="xxsmall", vertical_alignment="center"):
            line("Ready to analyze", "ready")
            line(doc.name, "filename")
            line(f"{Path(doc.name).suffix[1:].upper()}  ·  {size / 1024:.1f} KB", "note")
            if st.button(
                "Remove & replace", key="remove" + slot, icon=":material/close:", type="tertiary"
            ):
                state.docs.pop(slot)
                state.revision[slot] += 1
                st.rerun()
        return saved
    if paste:
        key = "input-" + rev
        content = st.text_area(
            "Paste job description",
            height=196,
            key=key,
            value=state.get("draft", ""),
            on_change=remember_paste,
            args=(key,),
            label_visibility="collapsed",
            max_chars=60000,
            placeholder="Paste the job description here, including responsibilities, skills and qualifications…",
        )
        raw = content.strip().encode()
        name = "Pasted job description.txt"
        if not raw:
            return None
    else:
        upload = st.file_uploader(
            "Upload " + kind,
            type=["pdf", "docx", "txt"],
            key="drop-" + rev,
            max_upload_size=10,
            label_visibility="collapsed",
        )
        if upload is None:
            return None
        raw, name = upload.getvalue(), upload.name
    try:
        parsed = parse(name, raw, kind)
    except UserError as error:
        st.error(str(error))
        return None
    saved = (parsed, fingerprint(raw), len(raw))
    if not paste:
        state.docs[slot] = saved
        st.rerun()
    return saved


def workspace():
    state = st.session_state
    conf = state.config
    with st.container(key="toolbar", horizontal=True, vertical_alignment="center"):
        st.html(
            '<div class="rl-path">Workspace <span aria-hidden="true">/</span> <b>New analysis</b></div>',
            width="stretch",
        )
        if st.button(
            "View sample report", icon=":material/visibility:", type="tertiary", key="tryDemo"
        ):
            demo()
    st.html(HERO)
    if state.get("report") and not state.report.demo:
        line(
            "Your last report stays available until you run a new analysis or clear the session.",
            "note",
        )
    left, right = st.columns(2, gap="small")
    with left, st.container(key="resumeBox", gap="small"):
        resume = document()
    with right, st.container(key="jobBox", gap="small"):
        job = document(True)

    with st.container(key="action", horizontal=True, vertical_alignment="center", gap="medium"):
        st.html(
            """<div class="rl-privacy"><span aria-hidden="true"></span>
            <div>Choosing <b>Analyze my fit</b> sends your document text to Gemini.
            <br>Review data use in Privacy &amp; Settings.</div></div>""",
            width="stretch",
        )
        with st.container(width=210, key="cta"):
            action = st.empty()
            clicked = action.button(
                "Analyze my fit",
                key="analyze",
                icon=":material/arrow_forward:",
                icon_position="right",
                width="stretch",
                type="primary",
            )
    requested = state.pop("retry_identity", None)
    identity = (
        (resume[1], job[1], conf.generation_models, conf.embedding) if resume and job else None
    )
    authorized = clicked or (requested is not None and requested == identity)
    if authorized:
        if not conf.key:
            st.info("Add a Gemini API key to analyze your files, or view the sample report.")
        elif not resume or not job:
            st.warning("Add a valid resume and a job description to continue.")
        else:
            if identity == state.get("identity"):
                go("results")
            # The informed button click is the authorization for this analysis only.
            action.html(PROCESSING)
            report = run_action(
                lambda: analyze(
                    resume[0],
                    job[0],
                    conf,
                    authorized,
                    state.setdefault("cache", {}),
                    lambda _: None,
                ),
            )
            if report:
                activate(report, identity)
                go("results")
            action.button(
                "Try again",
                key="retry",
                icon=":material/refresh:",
                width="stretch",
                type="primary",
                on_click=retry,
                args=(identity,),
            )
    if not conf.key:
        with st.expander("Set up Gemini  ·  API key not configured", icon=":material/key:"):
            st.write(
                "Set GEMINI_API_KEY in a local .env file or Streamlit secrets and restart the app."
            )
            st.link_button("Open Google AI Studio", "https://aistudio.google.com/api-keys")

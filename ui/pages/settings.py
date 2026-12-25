import streamlit as st

from core.security import clear_session
from ui.components import line, notice, title


def settings():
    state = st.session_state
    title("Privacy & Settings", "Control your session and review how analysis works.")
    st.subheader("Your data")
    st.write(
        "RoleLens processes uploads in server memory for this session. It has no document database. Analysis sends extracted text to Gemini. Interview answers and chat inputs are sent when you submit them. The illustrative demo stays local."
    )
    notice()
    st.write(
        "Clear Session removes active files, extracted content, vectors, edits, interview practice, chat and reports from app state. Existing downloads remain on your device."
    )
    if st.button("Clear Session", icon=":material/delete_sweep:", type="primary"):
        clear_session(state)
        st.rerun()
    st.divider()
    st.subheader("Server configuration")
    config = state.config
    line("Gemini key  ·  " + ("Configured" if config.key else "Missing"))
    line("Generation  ·  " + config.model)
    models = config.generation_models
    line("Timeout fallback  ·  " + (models[1] if len(models) > 1 else "Off"))
    line(
        "Active generation model  ·  "
        + state.get("cache", {}).get("routing", {}).get(models, models[0])
    )
    line("Embeddings  ·  " + config.embedding)
    line("Password gate  ·  " + ("Enabled" if config.password else "Off"))
    st.write("Manage these values in .env or Streamlit secrets. Restart after making changes.")

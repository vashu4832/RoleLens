import streamlit as st

from core.config import load_config
from core.security import authorized
from ui.art import BRAND
from ui.pages.chat import chat
from ui.pages.interview import interview
from ui.pages.results import results
from ui.pages.resume_coach import resume_coach
from ui.pages.settings import settings
from ui.pages.skills import skills
from ui.pages.workspace import workspace
from ui.styles import styles

st.set_page_config(
    page_title="RoleLens",
    page_icon=":material/center_focus_strong:",
    layout="wide",
    initial_sidebar_state="auto",
)
state = st.session_state
config = load_config(st.secrets)
if config.password and not state.get("authorized"):
    with st.container(width=420):
        st.title("RoleLens")
        with st.form("access", clear_on_submit=True):
            value = st.text_input("Access password", type="password")
            if st.form_submit_button("Continue", type="primary"):
                if authorized(value, config.password):
                    state.authorized = True
                    st.rerun()
                st.error("Incorrect password.")
    st.stop()
state.config = config
routes = [
    ("workspace", "New Analysis", "add_circle", workspace),
    ("results", "Analysis Results", "bar_chart", results),
    ("skills", "Skills Intelligence", "target", skills),
    ("coach", "Resume Coach", "edit_note", resume_coach),
    ("interview", "Interview Studio", "mic", interview),
    ("chat", "Ask RoleLens", "chat_bubble", chat),
    ("settings", "Privacy & Settings", "settings", settings),
]
pages = {
    key: st.Page(fn, title=name, default=key == "workspace", url_path=key)
    for key, name, _, fn in routes
}
state.pages = pages
page = st.navigation(list(pages.values()), position="hidden")
styles()
with st.sidebar, st.container(key="rail", gap="xxsmall"):
    st.html(BRAND)
    for key, name, icon, _ in routes:
        if key in ("workspace", "coach"):
            group = "Workspace" if key == "workspace" else "Preparation"
            st.html(f'<div class="rl-navlabel">{group}</div>')
        if key == "settings":
            st.html('<div class="rl-rule"></div>')
        active = page.title == name
        if (
            st.button(
                name,
                key=("selected-" if active else "nav-") + key,
                icon=f":material/{icon}:",
                width="stretch",
                type="tertiary",
            )
            and not active
        ):
            st.switch_page(pages[key])
    if not config.key:
        st.html(
            '<div class="rl-side-note">Gemini is not connected.<br>Try a synthetic example.</div>'
        )
        if st.button(
            "Explore demo",
            key="sideDemo",
            icon=":material/visibility:",
            width="stretch",
            type="tertiary",
        ):
            from ui.components import demo

            demo()
with st.container(key="body"):
    page.run()

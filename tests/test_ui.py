from unittest.mock import Mock

from streamlit.testing.v1 import AppTest
from test_parser import make_docx, make_pdf

from core.config import Config
from core.demo import example
from core.security import UserError
from ui.components import label


def test_untrusted_label():
    assert label("[click](https://bad)").startswith("\\[")


def start(monkeypatch):
    monkeypatch.setattr("core.config.load_config", lambda *_: Config())
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.exception
    return at


def click(at, key):
    at.button(key=key).click().run()
    assert not at.exception


def test_demo_navigation(monkeypatch):
    at = start(monkeypatch)
    click(at, "analyze")
    assert at.info
    click(at, "tryDemo")
    assert at.session_state.report.demo
    assert len(at.get("download_button")) == 2
    click(at, "nav-skills")
    assert len(at.selectbox) == 2
    click(at, "nav-coach")
    at.text_area[0].set_value("Tested edit").run()
    assert at.session_state.edits[0] == "Tested edit"
    click(at, "nav-interview")
    next(b for b in at.button if b.label == "Create practice set").click().run()
    at.text_area[0].set_value("I used Python.").run()
    next(b for b in at.button if b.label == "Review my answer").click().run()
    assert at.session_state.practice[0][1]
    click(at, "nav-chat")
    at.chat_input[0].set_value("What am I missing?").run()
    assert len(at.session_state.history) == 1
    click(at, "nav-settings")
    next(b for b in at.button if b.label == "Clear Session").click().run()
    assert not at.exception and "report" not in at.session_state
    assert "history" not in at.session_state and "cache" not in at.session_state


def test_empty_and_paste(monkeypatch):
    at = start(monkeypatch)
    assert len(at.file_uploader) == 1 and len(at.text_area) == 1 and not at.checkbox
    at.text_area[0].set_value("Hiring a Python developer").run()
    click(at, "uploadJob")
    assert len(at.file_uploader) == 2 and not at.text_area
    click(at, "pasteButton")
    assert at.text_area[0].value == "Hiring a Python developer"
    assert not at.exception
    click(at, "nav-results")
    assert not at.exception and "report" not in at.session_state


def test_upload_consent_reuse_and_replace(monkeypatch):
    monkeypatch.setattr("core.config.load_config", lambda *_: Config(key="synthetic"))
    provider = Mock(return_value=example())
    monkeypatch.setattr("ui.pages.workspace.analyze", provider)
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    pdf = make_pdf("Skills\nPython, PostgreSQL and REST API development")
    at.file_uploader[0].set_value(("sample.pdf", pdf, "application/pdf")).run()
    assert not at.exception and at.session_state.docs["resume"][0].name == "sample.pdf"
    click(at, "removeresume")
    at.file_uploader[0].set_value(
        (
            "sample.docx",
            make_docx(),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
    ).run()
    assert at.session_state.docs["resume"][0].name == "sample.docx"
    click(at, "uploadJob")
    at.file_uploader[0].set_value(
        (
            "role.pdf",
            make_pdf("Python developer required for server development"),
            "application/pdf",
        )
    ).run()
    assert "job" in at.session_state.docs
    assert not provider.called and not at.checkbox
    click(at, "analyze")
    assert provider.call_count == 1 and at.session_state.report.demo
    click(at, "nav-workspace")
    click(at, "analyze")
    assert provider.call_count == 1


def test_password_gate(monkeypatch):
    monkeypatch.setattr("core.config.load_config", lambda *_: Config(password="synthetic"))
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    assert not at.file_uploader
    at.text_input[0].set_value("wrong")
    at.button[0].click().run()
    assert at.error and not at.file_uploader
    at.text_input[0].set_value("synthetic")
    at.button[0].click().run()
    assert len(at.file_uploader) == 1 and at.text_area


def test_click_authorizes_only_selected_input_and_hides_analysis_log(monkeypatch):
    monkeypatch.setattr("core.config.load_config", lambda *_: Config(key="synthetic"))
    sent = []

    def analyze(resume, job, conf, authorized, cache, progress):
        assert authorized
        sent.append(job.blocks[0].text)
        progress("Private verification step")
        progress("Switching to another model")
        if len(sent) == 1:
            raise UserError("Try this request again")
        return example()

    monkeypatch.setattr("ui.pages.workspace.analyze", analyze)
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    click(at, "analyze")
    assert at.warning and not at.checkbox
    at.text_area[0].set_value("Looking for a Python engineer").run()
    at.file_uploader[0].set_value(("test.txt", b"Built a Python API", "text/plain")).run()
    click(at, "uploadJob")
    at.file_uploader[0].set_value(("job.txt", b"Other role", "text/plain")).run()
    click(at, "pasteButton")
    assert not sent
    click(at, "analyze")
    assert sent == ["Looking for a Python engineer"]
    assert not at.get("status") and not at.get("spinner")
    assert at.error[0].value == "Try this request again"
    assert all(
        "Private verification" not in line.value and "Switching to" not in line.value
        for line in at.markdown
    )
    click(at, "retry")
    assert len(sent) == 2 and at.session_state.report.demo and not at.error
    click(at, "nav-workspace")
    click(at, "uploadJob")
    assert at.session_state.docs["job"][0].name == "job.txt"
    click(at, "analyze")
    assert sent[-1] == "Other role"

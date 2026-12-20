import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from actions.file_monitor import FileMonitor
from actions.secretary import secretary_workflow
from database.db_manager import JarvisDB
import main


def test_secretary_workflows_create_expected_documents():
    cases = (
        ("agenda", "CSA Meeting Agenda"),
        ("minutes", "CSA Meeting Minutes"),
        ("announcement", "CSA Announcement"),
        ("portfolio", "CSA Secretary Portfolio Entry"),
    )

    for action, heading in cases:
        result = secretary_workflow({"action": action, "title": "Test event"})
        assert result.startswith(heading)


def test_file_monitor_reports_file_lifecycle(tmp_path: Path):
    monitor = FileMonitor([str(tmp_path)])
    note = tmp_path / "meeting-notes.txt"

    note.write_text("agenda", encoding="utf-8")
    assert ("created", str(note)) in monitor.scan()

    note.write_text("agenda\nAction: confirm venue", encoding="utf-8")
    assert ("modified", str(note)) in monitor.scan()

    note.unlink()
    assert ("deleted", str(note)) in monitor.scan()


def test_database_persists_returning_user_context(tmp_path: Path):
    db = JarvisDB(str(tmp_path / "jarvis.db"))
    task_id = db.add_task(
        "Prepare CSA secretary portfolio",
        "Collect minutes and event evidence",
        "high",
        "2026-09-25T10:00:00",
    )
    db.add_conversation("Remember my CSA work", "I will remember your active work.")

    context = db.get_startup_context()

    assert context["has_pending_work"] is True
    assert context["pending_tasks"][0]["id"] == task_id
    assert context["pending_tasks"][0]["title"] == "Prepare CSA secretary portfolio"
    assert context["last_conversation_at"]


def test_preferred_language_defaults_to_english(monkeypatch):
    monkeypatch.setattr(main, "_load_app_config", lambda: {})
    assert main._get_preferred_language() == "English"


def test_api_key_uses_environment_and_rejects_setup_placeholder(monkeypatch):
    monkeypatch.setattr(main, "_load_app_config", lambda: {"gemini_api_key": "config-key"})
    monkeypatch.setenv("GEMINI_API_KEY", "environment-key")
    assert main._get_api_key() == "environment-key"

    monkeypatch.setenv("GEMINI_API_KEY", "YOUR_API_KEY_HERE")
    assert main._get_api_key() == "config-key"

    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.setattr(main, "_load_app_config", lambda: {"gemini_api_key": "YOUR_API_KEY_HERE"})
    try:
        main._get_api_key()
    except RuntimeError as error:
        assert "Gemini API key is missing" in str(error)
    else:
        raise AssertionError("A setup placeholder must not be used as an API key.")


def test_microphone_queue_keeps_newest_audio_when_full():
    assistant = main.JarvisLive.__new__(main.JarvisLive)
    assistant.out_queue = asyncio.Queue(maxsize=1)
    assistant._queue_microphone_audio(b"old")
    assistant._queue_microphone_audio(b"new")

    assert assistant.out_queue.get_nowait() == {"data": b"new"}


def test_ui_accepts_only_real_api_keys():
    import ui

    assert ui._is_configured_api_key("valid-key")
    assert not ui._is_configured_api_key("")
    assert not ui._is_configured_api_key("YOUR_API_KEY_HERE")


def test_ui_uses_environment_api_key_without_config_file(monkeypatch, tmp_path: Path):
    import ui

    monkeypatch.setattr(ui, "API_FILE", tmp_path / "api_keys.json")
    monkeypatch.setenv("GEMINI_API_KEY", "environment-key")

    assert ui.MainWindow._check_config(SimpleNamespace())


def test_prompt_enables_natural_language_file_and_code_tasks():
    prompt = Path(main.PROMPT_PATH).read_text(encoding="utf-8")
    assert "Treat a clear request" in prompt
    assert "file_controller" in prompt
    assert "code_helper" in prompt
    assert "Never pretend to have accessed a file" in prompt

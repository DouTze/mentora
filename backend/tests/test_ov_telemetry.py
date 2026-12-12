"""OpenVINO telemetry opt-out: Mentora writes "0" when the user has not chosen, never sends anything itself,
and leaves an explicit choice alone."""
import pytest

pytest.importorskip("openvino_telemetry")

from app.llm import ov_telemetry


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(ov_telemetry, "_checked", False)
    sent = []
    from openvino_telemetry.backend import backend_ga4
    monkeypatch.setattr(backend_ga4.request, "urlopen", lambda *a, **k: sent.append(a))
    yield tmp_path, sent


def test_missing_consent_file_becomes_declined(home):
    tmp, sent = home
    ov_telemetry.decline_openvino_telemetry()
    assert (tmp / "intel" / "openvino_telemetry").read_text() == "0"
    assert sent == []


def test_explicit_choice_is_kept(home):
    tmp, sent = home
    (tmp / "intel").mkdir()
    (tmp / "intel" / "openvino_telemetry").write_text("1")
    ov_telemetry.decline_openvino_telemetry()
    assert (tmp / "intel" / "openvino_telemetry").read_text() == "1"
    assert sent == []


def test_runs_once_per_process(home):
    tmp, _ = home
    ov_telemetry.decline_openvino_telemetry()
    (tmp / "intel" / "openvino_telemetry").unlink()
    ov_telemetry.decline_openvino_telemetry()
    assert not (tmp / "intel" / "openvino_telemetry").exists()


def test_declined_file_stops_the_import_event(home):
    """The event `import openvino` sends goes through Telemetry(); with the file at "0" it has no consent."""
    tmp, sent = home
    ov_telemetry.decline_openvino_telemetry()
    from openvino_telemetry import Telemetry
    t = Telemetry(tid="G-TEST", app_name="OpenVINO", app_version="x", backend="ga4",
                  enable_opt_in_dialog=False, disable_in_ci=True)
    assert t.consent is False
    t.send_event("ov", "import", "general_import")
    assert sent == []

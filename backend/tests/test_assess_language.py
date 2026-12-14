"""The assessment prompt asks for its reader-facing text (feedback, hint, probe) in the session's output language: a
session on an English material gets English feedback, like its guides and questions; legacy sessions stay 繁體中文."""
import json
from pathlib import Path
from types import SimpleNamespace

from app.tutor import engine, library
from app.tutor.engine import FALLBACK
from app.tutor.session import TutorService

ITEM = json.loads((Path(__file__).parent.parent / "evals/assessment/items.json").read_text(encoding="utf-8"))["items"][0]
EN = {"code": "src", "name": "英文"}


def build(session: dict | None):
    q = {"id": "q1", "type": "diagnostic", "concept_id": ITEM["concept"]["id"], **ITEM["question"]}
    content = {"id": "c", "title": ITEM["content_title"], "concepts": [ITEM["concept"]], "questions": [q]}
    svc = SimpleNamespace(db=SimpleNamespace(list_turns=lambda sid: [], get_session=lambda sid: session))
    strategy = library.load_strategies()["rules-v1"]
    state = engine.initial_state(content)
    return svc, content, strategy, state, q, engine.get_concept(content, q["concept_id"])


def prompt_for(session: dict | None, **kw) -> str:
    svc, content, strategy, state, q, concept = build(session)
    messages, _ = TutorService._build_request(svc, content, strategy, state, q, concept, "an answer", "s1", **kw)
    return messages[0]["content"]


def test_a_session_on_an_english_material_asks_for_english_feedback():
    p = prompt_for({"workflow_meta": {"output_language": EN}})
    assert "用英文" in p and "繁體中文" not in p


def test_a_session_in_chinese_and_a_legacy_session_keep_traditional_chinese():
    assert "用繁體中文" in prompt_for({"workflow_meta": {"output_language": {"code": "zh", "name": "繁體中文"}}})
    assert "用繁體中文" in prompt_for({"workflow_meta": None})
    assert "用繁體中文" in prompt_for(None)


def test_an_explicit_language_wins_over_the_stored_one():
    assert "用英文" in prompt_for({"workflow_meta": {"output_language": {"code": "zh", "name": "繁體中文"}}}, out=EN)


def test_load_prompt_without_a_language_is_traditional_chinese():
    assert "用繁體中文" in library.load_prompt("assess")
    assert "用英文" in library.load_prompt("assess", EN)


def test_the_language_stored_when_a_session_starts_reaches_the_prompt(tmp_path):
    """Through the database the learning graph uses: a session started on an English material (workflow_meta
    output_language, as workflows/service.py stores it) is assessed in English."""
    from app.db import Database
    db = Database(tmp_path / "db.sqlite3")
    _, content, strategy, state, q, concept = build(None)
    row = db.create_session(content, strategy, {}, state, workflow_runner="langgraph",
                            workflow_meta={"output_language": EN})
    messages, _ = TutorService._build_request(SimpleNamespace(db=db), content, strategy, state, q, concept,
                                              "an answer", row["id"])
    assert "用英文" in messages[0]["content"]


def _decide(feedback: str, assessment: str, hints: list[str]):
    from app.models import ModelJudgement
    _, content, strategy, state, q, _ = build(None)
    content["questions"][0]["hints"] = hints
    j = ModelJudgement(assessment=assessment, feedback=feedback)
    return engine.decide(state, j, strategy, content)[1]


def test_the_engines_own_probe_and_hint_follow_the_feedback_language():
    """When the model leaves the probe or hint out, the engine's stand-in is in the feedback's language."""
    assert _decide("Your answer is too short to judge.", "unclear", []).probe == FALLBACK["en"]["probe"]
    assert _decide("You found the link, but not the cause.", "partial", []).hint == FALLBACK["en"]["hint"]
    assert _decide("你找到了關聯，但還不是原因。", "partial", []).hint == FALLBACK["zh"]["hint"]
    assert _decide("Close.", "partial", ["What else changes?"]).hint == "What else changes?"   # the question's own hint first

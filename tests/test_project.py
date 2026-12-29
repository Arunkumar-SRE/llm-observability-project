"""Run with: python -m pytest"""
import json

import pytest

from helpdesk import agent, policies, tracing
from helpdesk.agent import ask
from helpdesk.checks import follows_page, page_is_current

QUESTION = "My card was blocked, what should I do?"


@pytest.fixture(autouse=True)
def separate_files(tmp_path, monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("MODEL", "practice")
    monkeypatch.setattr(agent, "AGENTS", {})
    monkeypatch.setattr(tracing, "DATA", tmp_path)
    monkeypatch.setattr(tracing, "TRACES", tmp_path / "traces.jsonl")
    monkeypatch.setattr(tracing, "FEEDBACK", tmp_path / "feedback.jsonl")


def test_old_search_has_the_bug():
    result = ask(QUESTION)
    assert result["page"] == "blocked-card-2022.md"
    assert "Form B-12" in result["answer"]


def test_fixed_search_uses_the_current_page():
    result = ask(QUESTION, fixed=True)
    assert result["page"] == "blocked-card-2026.md"
    assert "Form B-12" not in result["answer"]


def test_trace_has_model_tool_model():
    kinds = [r.run_type for r in tracing.steps(ask(QUESTION)["trace"]) if r.run_type in ("llm", "chat_model", "tool")]
    assert [k.replace("chat_model", "llm") for k in kinds] == ["llm", "tool", "llm"]


def test_only_the_date_check_finds_the_wrong_answer():
    wrong = ask(QUESTION)
    assert follows_page(wrong)  # looks fine to this check
    assert not page_is_current(wrong)  # this one finds it


def test_personal_details_are_not_saved():
    ask(f"{QUESTION} My card is 4111 1111 1111 1111, mail asha@example.com, phone +91 98765 43210")
    saved = tracing.TRACES.read_text(encoding="utf-8")
    assert "4111" not in saved and "asha@" not in saved and "98765" not in saved
    assert "<card number>" in saved


def test_a_failure_is_recorded(monkeypatch):
    def broken(*args):
        raise RuntimeError("policy folder is missing")

    monkeypatch.setattr(policies, "search", broken)
    result = ask(QUESTION, chat_id="broken-chat")
    assert "policy folder is missing" in result["error"]
    assert json.loads(tracing.TRACES.read_text(encoding="utf-8"))["error"]


def test_person_request_creates_a_ticket():
    assert "ticket T-" in ask("I want to talk to a person")["answer"]


def test_unknown_question_is_not_invented():
    result = ask("Do you sell travel insurance?")
    assert result["page"] is None
    assert "could not find" in result["answer"]

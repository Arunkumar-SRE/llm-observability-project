"""Tests for the stale page check that runs inside LangSmith."""
import json

from alerts.doc_freshness import perform_eval
from helpdesk import policies

QUESTION = "My card was blocked, what should I do?"


def score(page):
    # LangSmith wraps the tool's text in a message.
    return perform_eval({"outputs": {"output": {"type": "tool", "content": json.dumps(page)}}})


def test_old_page_scores_0():
    assert score(policies.search(QUESTION, only_current=False)) == {"page_found": 1, "doc_freshness": 0}


def test_current_page_scores_1():
    assert score(policies.search(QUESTION, only_current=True)) == {"page_found": 1, "doc_freshness": 1}


def test_page_without_status_counts_as_old():
    assert score({"page": "new-page.md", "text": "Hello"}) == {"page_found": 1, "doc_freshness": 0}


def test_no_page_or_broken_data_is_visible():
    assert score({"page": None, "text": ""}) == {"page_found": 0}
    assert perform_eval({"outputs": {"output": "not json"}}) == {"page_found": 0}
    assert perform_eval({"outputs": None}) == {"page_found": 0}

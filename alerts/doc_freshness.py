"""The stale page check that runs inside LangSmith (an online code evaluator).

Paste this file into LangSmith: Tracing > Online Evaluators > + Evaluator > Code Evaluator.
Run it on: Runs, where the name is search_policy.
It gives each search two scores:
  page_found     1 = a page came back, 0 = nothing, or data it could not read
  doc_freshness  1 = current page, 0 = old page or no status
"""
import json


def find_page(value):
    """Find the policy page in the tool's output, however LangSmith wrapped it."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return None
    if isinstance(value, dict):
        if "page" in value:
            return value
        for item in value.values():
            page = find_page(item)
            if page:
                return page
    return None


def perform_eval(run, example=None):
    page = find_page(run.get("outputs"))
    if not page or not page.get("page"):
        return {"page_found": 0}  # no page, so there is no freshness to score
    return {"page_found": 1, "doc_freshness": 1 if page.get("status") == "current" else 0}

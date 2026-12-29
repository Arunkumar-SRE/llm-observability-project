"""Step 5: run the dataset against the old and the fixed search.

Add --langsmith to run the same test as an experiment in LangSmith.
"""
import json
import sys
from pathlib import Path

from helpdesk.agent import ask
from helpdesk.tracing import client, langsmith_on

NAME = "card-help-questions"
rows = json.loads(Path(__file__).with_name("dataset.json").read_text(encoding="utf-8"))


def right_page(outputs, reference_outputs):
    return outputs["page"] == reference_outputs["right_page"]


def right_answer(outputs, reference_outputs):
    reply = outputs["answer"].lower()
    return reference_outputs["must_say"].lower() in reply and reference_outputs["must_not_say"].lower() not in reply


def run_agent(fixed):
    def target(inputs):
        result = ask(inputs["question"], fixed=fixed, save=False)
        return {"answer": result["answer"], "page": result["page"]}

    return target


def test_here(fixed):
    passed = 0
    print("FIXED SEARCH" if fixed else "OLD SEARCH")
    for row in rows:
        outputs = run_agent(fixed)(row)
        ok = right_page(outputs, row) and right_answer(outputs, row)
        passed += ok
        print("  PASS " if ok else "  FAIL ", row["question"], "->", outputs["page"])
    print(f"  {passed} of {len(rows)} passed\n")
    return passed


def test_in_langsmith():
    if not client().has_dataset(dataset_name=NAME):
        client().create_dataset(NAME, description="Questions with the correct policy page and wording")
        client().create_examples(
            dataset_name=NAME,
            examples=[
                {"inputs": {"question": r["question"]}, "outputs": {k: v for k, v in r.items() if k != "question"}}
                for r in rows
            ],
        )
    for fixed in (False, True):
        client().evaluate(
            run_agent(fixed),
            data=NAME,
            evaluators=[right_page, right_answer],
            experiment_prefix="fixed-search" if fixed else "old-search",
        )


if __name__ == "__main__":
    if "--langsmith" in sys.argv:
        if not langsmith_on():
            raise SystemExit("Turn on LangSmith first (step 2).")
        test_in_langsmith()
    else:
        test_here(fixed=False)
        all_good = test_here(fixed=True) == len(rows)
        raise SystemExit(0 if all_good else 1)  # 1 stops a release pipeline

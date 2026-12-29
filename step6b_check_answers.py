"""Step 6b: score saved answers automatically.

Add a number to check only a part of them, for example 0.5 for about half.
"""
import random
import sys

from helpdesk.checks import CHECKS
from helpdesk.tracing import FEEDBACK, TRACES, give_feedback, load

share = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
already = {f["trace_id"] for f in load(FEEDBACK) if f["name"] in CHECKS}
todo = [t for t in load(TRACES) if t["page"] and not t["error"] and t["trace_id"] not in already]
todo = [t for t in todo if random.random() < share]

print(f"{'follows_page':<14}{'page_is_current':<17}question")
for trace in todo:
    scores = {name: check(trace) for name, check in CHECKS.items()}
    for name, ok in scores.items():
        give_feedback(trace["trace_id"], name, 1 if ok else 0)
    marks = {name: "pass" if ok else "FAIL" for name, ok in scores.items()}
    print(f"{marks['follows_page']:<14}{marks['page_is_current']:<17}{trace['question'][:60]}")
print(f"\nChecked {len(todo)} answers.")

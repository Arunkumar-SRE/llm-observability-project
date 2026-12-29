"""Step 3: play the customer and score the last answer."""
import sys

from helpdesk.tracing import TRACES, give_feedback, load

traces = load(TRACES)
if not traces:
    raise SystemExit("No trace yet. Run step1_ask.py first.")
last = traces[-1]
print("CUSTOMER:", last["question"])
print("AGENT:   ", last["answer"])

choice = sys.argv[1] if len(sys.argv) > 1 else input("Did this help? Type up or down: ").strip().lower()
if choice not in ("up", "down"):
    raise SystemExit("Please type up or down.")
comment = " ".join(sys.argv[2:])
give_feedback(last["trace_id"], "customer_thumbs", 1 if choice == "up" else 0, comment)
print(f"Saved thumbs {choice} for trace {last['trace_id']}")

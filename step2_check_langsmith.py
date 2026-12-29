"""Step 2: check that your traces reach LangSmith."""
import logging

from langsmith.address import resolve_destination

from helpdesk.agent import ask
from helpdesk.tracing import SEND_ERRORS, langsmith_on

if not langsmith_on():
    raise SystemExit("LangSmith is off. In .env set LANGSMITH_TRACING=true and fill in LANGSMITH_API_KEY.")
try:
    project, agent = resolve_destination()
except Exception as problem:
    raise SystemExit(f"Check your .env file: {problem}")

logging.getLogger("langsmith").setLevel(logging.CRITICAL)  # we print our own message below
print("Sending one trace to:", f"project '{project}'" if project else f"agent '{agent['id']}' ({agent['environment']})")
result = ask("My card was blocked, what should I do?")
if SEND_ERRORS:
    reason = str(SEND_ERRORS[0]).split("trace=")[0][:300]
    raise SystemExit(f"LangSmith did not accept it. Check the key, the region and the agent ID in .env.\nReason: {reason}")
print("Sent. Look for this trace in LangSmith:", result["trace_id"])

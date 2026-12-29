"""Step 1: ask the agent one question and read its trace."""
import sys

from helpdesk.agent import ask
from helpdesk.tracing import print_trace

question = " ".join(sys.argv[1:]) or "My card was blocked, what should I do?"
result = ask(question)

print("CUSTOMER:", question)
print("AGENT:   ", result["answer"])
print()
print_trace(result)

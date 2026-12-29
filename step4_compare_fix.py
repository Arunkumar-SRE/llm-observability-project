"""Step 4: ask the same question with the old search and with the fixed search."""
from helpdesk.agent import ask

question = "My card was blocked, what should I do?"
for fixed in (False, True):
    result = ask(question, fixed=fixed, save=False)
    print("FIXED SEARCH" if fixed else "OLD SEARCH")
    print("  page: ", result["page"], f"({result['page_status']})")
    print("  reply:", result["answer"])
    print()

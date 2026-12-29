"""Step 6a: send a few customer questions, so there is something to monitor.

Uses the old search. Add --fixed to use the fixed search.
"""
import sys

from helpdesk.agent import ask

CHATS = [
    ["My card was blocked, what should I do?", "I want to talk to a person"],
    ["I lost my card"],
    ["Card is blocked", "How can I change my credit limit?"],
    ["My card was blocked, what should I do? My card number is 4111 1111 1111 1111"],
    ["Do you sell travel insurance?"],
]

fixed = "--fixed" in sys.argv
count = 0
for number, questions in enumerate(CHATS, start=1):
    for question in questions:
        ask(question, chat_id=f"chat-{'fixed' if fixed else 'old'}-{number}", fixed=fixed)
        count += 1
print(f"Sent {count} questions in {len(CHATS)} chats, using the {'fixed' if fixed else 'old'} search.")

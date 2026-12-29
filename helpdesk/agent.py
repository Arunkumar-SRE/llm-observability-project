"""The help desk agent: one model, two tools."""
import json
import os
import uuid

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

from helpdesk import policies, tracing
from helpdesk.practice_model import PracticeModel

RULES = (
    "You are the help desk of Sample Bank. Always use search_policy before you answer. "
    "Answer only from the page it returns, in two or three short sentences. "
    "If the customer wants a person, use create_ticket."
)


def make_search_tool(only_current):
    @tool
    def search_policy(question: str) -> str:
        """Find the bank policy page that answers the customer's question."""
        page = policies.search(question, only_current)
        return json.dumps(page or {"page": None, "text": ""})

    return search_policy


@tool
def create_ticket(problem: str) -> str:
    """Create a ticket so that a person contacts the customer."""
    return json.dumps({"ticket": "T-" + uuid.uuid4().hex[:6].upper()})


def make_model():
    name = os.getenv("MODEL", "practice")
    return PracticeModel() if name == "practice" else init_chat_model(name)


def make_agent(fixed=False):
    return create_agent(
        make_model(),
        tools=[make_search_tool(only_current=fixed), create_ticket],
        system_prompt=RULES,
        checkpointer=InMemorySaver(),  # remembers the chat
        name="card_help_agent",
    )


AGENTS = {}  # one agent per search version, so it remembers its chats


def ask(question, chat_id=None, fixed=False, save=True):
    """Send one customer message. Returns the answer and its trace.

    Use save=False for tests, so they do not mix with customer questions.
    """
    if fixed not in AGENTS:
        AGENTS[fixed] = make_agent(fixed)
    agent = AGENTS[fixed]
    chat_id = chat_id or "chat-" + uuid.uuid4().hex[:8]
    config = {
        "run_name": "card_help_agent",
        "configurable": {"thread_id": chat_id},
        "metadata": {"thread_id": chat_id, "search_version": "fixed" if fixed else "old"},
    }
    return tracing.record(
        lambda callbacks: agent.invoke({"messages": [("user", question)]}, {**config, "callbacks": callbacks}),
        question=question,
        chat_id=chat_id,
        version="fixed" if fixed else "old",
        keep=save,
    )

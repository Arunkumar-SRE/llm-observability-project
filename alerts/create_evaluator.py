"""Create the stale page check in LangSmith. Run it once: python alerts/create_evaluator.py

It uses a basic code evaluator, so it needs no LangSmith Sandbox and no card on file.
It scores new search_policy runs in the place your .env sends traces to.
"""
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from langsmith import Client  # noqa: E402

NAME = "doc_freshness"


def attach(client, evaluator_id, project_id):
    """Run the evaluator on every new search_policy run in this project."""
    rule = {
        "display_name": NAME,
        "evaluator_id": str(evaluator_id),
        "session_id": project_id,
        "filter": 'eq(name, "search_policy")',
        "sampling_rate": 1,
        "is_enabled": True,
        "extend_evaluator_trace_retention": False,  # keep the normal, cheaper retention
    }
    client.request_with_retries("POST", "/runs/rules", json=rule)


async def main(project_id):
    client = Client()
    async for old in client.evaluators.list(name_contains=NAME):
        if old.name == NAME:
            raise SystemExit(f"{NAME} already exists ({old.id}). Delete it in LangSmith first.")
    created = await client.evaluators.create(
        name=NAME,
        type="code",
        code_evaluator={
            "code": (ROOT / "alerts" / "doc_freshness.py").read_text(encoding="utf-8"),
            "language": "python",
            "advanced_features_enabled": False,
        },
    )
    attach(client, created.evaluator.id, project_id)
    print(f"Created {NAME}. It scores every new search_policy run.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python alerts/create_evaluator.py <tracing project ID>  (copy it with the ID button in Tracing)")
    asyncio.run(main(sys.argv[1]))

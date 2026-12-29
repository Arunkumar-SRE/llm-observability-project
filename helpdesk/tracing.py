"""Everything about traces: collect, print, save, hide personal details, send."""
import json
import os
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import langsmith
from langchain_core.tracers.run_collector import RunCollectorCallbackHandler
from langsmith.address import resolve_destination
from langsmith.anonymizer import create_anonymizer

DATA = Path(__file__).resolve().parent.parent / "data"
TRACES = DATA / "traces.jsonl"
FEEDBACK = DATA / "feedback.jsonl"

# Personal details that must never be saved or sent.
HIDE = [
    {"pattern": re.compile(r"\b\d(?:[ -]?\d){12,18}\b"), "replace": "<card number>"},
    {"pattern": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "replace": "<email>"},
    {"pattern": re.compile(r"(?:\+91[ -]?)?\b[6-9]\d{4}[ -]?\d{5}\b"), "replace": "<phone>"},
]
SEND_ERRORS = []


def hide(text):
    for rule in HIDE:
        text = rule["pattern"].sub(rule["replace"], text)
    return text


def langsmith_on():
    return os.getenv("LANGSMITH_TRACING", "").lower() == "true" and bool(os.getenv("LANGSMITH_API_KEY"))


@lru_cache
def client():
    """The LangSmith client. The anonymizer cleans data before it leaves your computer."""
    return langsmith.Client(anonymizer=create_anonymizer(HIDE), tracing_error_callback=SEND_ERRORS.append)


def record(work, question, chat_id, version, keep=True):
    """Run the agent once, keep its trace, and save a short summary."""
    if langsmith_on():
        sending = langsmith.tracing_context(enabled=True, client=client())
    else:
        sending = langsmith.tracing_context(enabled=False)
    error, answer = None, ""
    collector = RunCollectorCallbackHandler()  # keeps the trace on your computer too
    with sending:
        try:
            answer = work([collector])["messages"][-1].text
        except Exception as problem:  # keep the failed trace too
            error = f"{type(problem).__name__}: {problem}"
    if langsmith_on():
        client().flush()

    trace = collector.traced_runs[-1]
    page = find_page(trace)
    summary = {
        "trace_id": str(trace.id),
        "chat_id": chat_id,
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "version": version,
        "question": hide(question),
        "answer": hide(answer),
        "page": page.get("page"),
        "page_date": page.get("date"),
        "page_status": page.get("status"),
        "page_text": page.get("text", ""),
        "ms": milliseconds(trace),
        "tokens": sum(tokens(r) for r in steps(trace)),
        "error": error,
    }
    if keep:
        save(TRACES, summary)
    return {**summary, "trace": trace}


def steps(run):
    """The run itself, followed by every step inside it."""
    yield run
    for child in run.child_runs:
        yield from steps(child)


def milliseconds(run):
    return round((run.end_time - run.start_time).total_seconds() * 1000) if run.end_time else 0


def tokens(run):
    if run.run_type not in ("llm", "chat_model"):
        return 0
    try:
        message = run.outputs["generations"][0][0]["message"]
        usage = message.usage_metadata if hasattr(message, "usage_metadata") else message["kwargs"]["usage_metadata"]
        return usage["total_tokens"]
    except (KeyError, TypeError, IndexError):
        return 0


def tool_text(run):
    output = (run.outputs or {}).get("output", "")
    return getattr(output, "content", output)


def find_page(trace):
    for run in steps(trace):
        if run.name == "search_policy" and run.outputs:
            return json.loads(tool_text(run))
    return {}


def print_trace(result):
    """Print the steps that matter: model calls and tool calls."""
    trace = result["trace"]
    print(f"TRACE {result['trace_id']}  ({result['ms']} ms, {result['tokens']} tokens)")
    number = 0
    for run in steps(trace):
        if run.run_type not in ("llm", "chat_model", "tool"):
            continue
        number += 1
        kind = "tool " if run.run_type == "tool" else "model"
        print(f"  {number}. {kind}  {run.name}  ({milliseconds(run)} ms)")
        if run.name == "search_policy" and run.outputs:
            page = json.loads(tool_text(run))
            print(f"            page:   {page.get('page')}")
            print(f"            date:   {page.get('date')}")
            print(f"            status: {page.get('status')}")
        if run.error:
            print(f"            ERROR: {run.error.splitlines()[0]}")
    if result["error"]:
        print(f"  FAILED: {result['error']}")


def save(file, row):
    DATA.mkdir(exist_ok=True)
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def load(file):
    if not file.exists():
        return []
    return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line]


def give_feedback(trace_id, name, score, comment=""):
    """Save a score for one trace. Sends it to LangSmith too when that is on."""
    save(FEEDBACK, {"trace_id": trace_id, "name": name, "score": score, "comment": hide(comment)})
    if langsmith_on():
        project, agent = resolve_destination()  # where the trace was sent
        place = {"address": agent} if agent else {"session_id": project_id(project)}
        client().create_feedback(
            run_id=trace_id, trace_id=trace_id, key=name, score=score, comment=hide(comment), **place
        )
        client().flush()


@lru_cache
def project_id(name):
    return client().read_project(project_name=name).id

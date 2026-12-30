# What LangSmith monitors in this project, and how

An SRE's view of a small AI agent.

## Why normal monitoring is not enough

These numbers come from 17 practice questions sent to the version with the bug:

| Signal | Result | Looks healthy? |
| --- | --- | --- |
| Error rate | 0% | Yes |
| Latency P50 | 47 ms | Yes |
| Answers that match the page they used | 12 of 12 | Yes |
| **Answers that used an outdated page** | **8 of 12** | **No** |

The service was up, fast and wrong. Only a check on the quality of the answer showed it.

This is a small demo with a planted bug and a practice model, so read the numbers as
an example, not a benchmark. The other 5 questions did not use a policy page.

## How the data gets to LangSmith

```mermaid
flowchart LR
    Q[Customer question] --> A[Agent]
    A --> M[Model call]
    A --> T[Tool call]
    M --> R[Trace]
    T --> R
    R --> H[Hide personal details]
    H --> L[LangSmith]
    R --> F[Summary in data/traces.jsonl]
```

1. `.env` holds the switch (`LANGSMITH_TRACING=true`), the key and the destination.
2. `helpdesk/tracing.py` turns tracing on around each agent run with `langsmith.tracing_context`.
3. LangChain reports every model call and tool call by itself. The agent needs no extra code.
4. Card numbers, emails and phone numbers are masked before anything leaves the computer.

One question gives this trace:

```
card_help_agent                  102 ms   the whole request
├── PracticeModel   (model)       41 ms   chooses the tool
├── search_policy   (tool)        13 ms   returns a policy page
└── PracticeModel   (model)        2 ms   writes the reply
```

## What is monitored today

| SRE question | What is recorded | Where it comes from |
| --- | --- | --- |
| Traffic: how much is it used? | One trace per question, grouped by chat | `thread_id` in `helpdesk/agent.py` |
| Latency: is it slow, and where? | Time of the request and of each step | LangChain, automatic |
| Errors: did it fail, and where? | The failed step and its message | LangChain, automatic |
| Usage: how many tokens? | Input and output tokens per model call | The model's `usage_metadata` |
| Change: did a release cause it? | `search_version`, old or fixed | Metadata in `helpdesk/agent.py` |
| Cause: why this answer? | Input and output of each step | LangChain, automatic |
| Quality: is the source valid? | `page_is_current` score | `helpdesk/checks.py`, run by step 6b |
| Quality: does the reply match the source? | `follows_page` score | `helpdesk/checks.py`, run by step 6b |
| Users: are they happy? | `customer_thumbs` score | Step 3 |

`python step6c_health_report.py` shows a local version of this, with alert limits.

Tokens here are rough estimates from the practice model, and it has no cost.
Connect a real model to see real tokens and cost.

## Finding the bug, like an incident

1. **Detect:** the "old page used" alert fires at 67%. The limit is 10%.
2. **Investigate:** open a failing trace and look at `search_policy`. It returned `blocked-card-2022.md`.
3. **Cause:** the search ignored the page's `status`, so an old policy could win.
4. **Fix:** search only pages marked `current` (`helpdesk/policies.py`).
5. **Verify:** `python step5_test_dataset.py` goes from 2 of 4 passed to 4 of 4.
6. **Prevent:** the same command returns exit code 1 if the fixed search fails, so a pipeline can stop the release.

## The stale page alert

```mermaid
flowchart LR
    S[search_policy run] --> E[doc_freshness check]
    E --> A[LangSmith alert]
    A --> K[Slack]
```

1. **Score:** LangSmith runs `alerts/doc_freshness.py` on every new `search_policy` run. A current page scores 1, an old one 0.
2. **Alert:** it fires when the average `doc_freshness` is below 1 in the last 15 minutes, so one old page is enough.
3. **Notify:** the message goes to a Slack channel.

### Try it yourself

1. **Install:** follow "Start" in the [README](README.md). No AI key is needed.
2. **Connect LangSmith:** create an account and an API key. In `.env`, set `LANGSMITH_TRACING=true`, add your key, and pick option A or B.
3. **Send one question:** run `python step2_check_langsmith.py`. It tells you if the key or settings are wrong.
4. **Add the check:** in LangSmith, open Tracing and copy the project ID with the ID button. Then run `python alerts/create_evaluator.py <project ID>`.
5. **Get the first score:** run `python step1_ask.py` and wait 2 to 3 minutes. `doc_freshness` appears in LangSmith only after the first score.
6. **Create the alert:** in LangSmith, open Monitoring > Alerts > + Alert. Choose Feedback Score, `doc_freshness`, average < 1, last 15 minutes. Under notifications, connect Slack and pick a channel.
7. **Test it:** run `python step1_ask.py` again. It uses the old page, so Slack should get a message in a few minutes.

Good to know:

- It is not instant. In our tests Slack got the alert about 4 minutes after the question. The score took 2 to 3 of those.
- An evaluator made in the LangSmith page needs a Sandbox, which asked for a payment card on the free plan. The script makes a basic one that does not.
- A search that finds no page gets `page_found` = 0 and no freshness score, so it does not trigger this alert.

## Set it up in your own agent

**1. Install and configure.** Run `pip install langsmith python-dotenv`, then add this to `.env`:

```
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-key
LANGSMITH_PROJECT=my-agent
```

If your LangSmith page shows an agent list instead of projects, use the two
`LANGSMITH_AGENT_...` settings in `.env.example` in place of `LANGSMITH_PROJECT`.

**2. Trace every step.** LangChain and LangGraph do this by themselves. For your own functions:

```python
from dotenv import load_dotenv
load_dotenv()

from langsmith import traceable

@traceable(run_type="tool")
def search_policy(question):
    return {"text": "Open the bank app and tap Unblock.", "status": "current"}

@traceable(metadata={"version": "v1"})
def agent(question):
    page = search_policy(question)
    return page["text"]

print(agent("My card is blocked"))
```

**3. Add context.** Record the version, the chat and the source's date or status, so you can compare and filter.

**4. Hide personal details** before traces are sent. See `HIDE` and `client()` in `helpdesk/tracing.py`.

**5. Score the answers.** Check the source as well as the reply. See `helpdesk/checks.py`.

**6. Test before each release** with a small dataset of questions and correct answers. See `step5_test_dataset.py`.

**7. Alert** on errors, latency, cost and quality scores in LangSmith.

## Status against common requirements

| Requirement | In this project |
| --- | --- |
| LLM execution tracking | Working |
| AI response quality | Working with a dataset and scripts. LangSmith also scores page freshness live |
| Token and cost visibility | Tokens only, as estimates. Cost needs a real model |
| Cost threshold alert | Not set up |
| Notifications (Slack, PagerDuty) | Slack is set up for the stale page alert |
| Hard daily limit | Not set up |
| Distributed tracing (OpenTelemetry) | Not set up |
| Infrastructure monitoring | Not set up. Needs another tool, such as Prometheus and Grafana |

## What you can add in LangSmith

Only the stale page alert above is set up. You configure the rest in your LangSmith account.

| Need | LangSmith feature | Limit to know |
| --- | --- | --- |
| Alert on cost, errors, latency or quality | [Alerts](https://docs.langchain.com/langsmith/alerts) | Looks back 60 minutes at most |
| Send alerts to Slack or PagerDuty | Alerts, notification settings | Set for each alert |
| Charts over time | [Dashboards](https://docs.langchain.com/langsmith/dashboards) | |
| Score live answers automatically | [Online evaluators](https://docs.langchain.com/langsmith/online-evaluations-llm-as-judge) | An AI judge costs tokens too |
| Stop spending at a daily limit | [LLM Gateway spend policies](https://docs.langchain.com/langsmith/llm-gateway-spend-policies) | Beta. In dollars, and can go slightly over |
| Send traces to other tools too | [OpenTelemetry](https://docs.langchain.com/langsmith/trace-with-opentelemetry) | |

## What LangSmith does not replace

It does not watch servers. Keep a tool such as Prometheus and Grafana for CPU, memory,
disk and containers. An exact daily *token* limit also needs your own counter, for
example in Redis, because the Gateway's token limits are per minute or per hour.

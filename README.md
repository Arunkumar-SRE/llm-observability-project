# Card help agent: LLM observability project

A small AI agent for a made-up bank. It gives a wrong answer without any error.
You find out why by reading its trace, then you fix it, test it and monitor it.

It runs free on your computer. No AI key is needed. LangSmith is optional.

## Start (Windows)

You need Python 3.11 or newer. Open a terminal in this folder:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    python step1_ask.py

On Mac or Linux use `source .venv/bin/activate` and `cp`.

## The steps

| Command | What you learn |
| --- | --- |
| `python step1_ask.py` | Read a trace and see which policy page was used |
| `python step2_check_langsmith.py` | Send traces to LangSmith |
| `python step3_feedback.py` | Save a thumbs up or down for an answer |
| `python step4_compare_fix.py` | Compare the old search with the fixed one |
| `python step5_test_dataset.py` | Test both with questions and correct answers |
| `python step6a_send_traffic.py` | Create some customer questions |
| `python step6b_check_answers.py` | Score the answers automatically |
| `python step6c_health_report.py` | See latency, errors, quality and alerts |
| `python step7_hide_details.py` | Hide card numbers, emails and phone numbers |
| `python -m pytest` | Run the project's own tests |

To start again from zero, delete the `data` folder.

**For SREs:** [what LangSmith monitors in this project, and how](MONITORING.md).

## Where things are

| File | What it does |
| --- | --- |
| `helpdesk/agent.py` | The agent: one model and two tools |
| `helpdesk/policies.py` | The policy search. The bug and the fix are here |
| `helpdesk/tracing.py` | Collects, prints, hides and sends traces |
| `helpdesk/checks.py` | The automatic checks |
| `helpdesk/practice_model.py` | The free stand-in for a real AI model |
| `policies/` | The bank's policy pages, including the old one from 2022 |
| `dataset.json` | Test questions with their correct answers |

## Good to know

- The bank, its policies and its customers are invented. Do not add real customer data.
- The practice model follows simple rules, so its times and token counts are not realistic.
- Set `MODEL` in `.env` to use a real AI model. Some providers charge for this.
- Hiding works by pattern. It covers card numbers, emails and Indian mobile numbers, not names or addresses.

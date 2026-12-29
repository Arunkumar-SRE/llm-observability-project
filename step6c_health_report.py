"""Step 6c: a small health report, like a dashboard with alerts."""
from helpdesk.tracing import FEEDBACK, TRACES, load

LIMITS = {"error rate": 5, "old page used": 10, "thumbs down": 20}  # percent


def percentile(numbers, p):
    numbers = sorted(numbers)
    return numbers[min(len(numbers) - 1, int(len(numbers) * p / 100))]


def fail_rate(name, traces, feedback):
    ids = {t["trace_id"] for t in traces}
    scores = [f["score"] for f in feedback if f["name"] == name and f["trace_id"] in ids]
    return round(100 * scores.count(0) / len(scores)) if scores else None


def report(traces, feedback):
    times = [t["ms"] for t in traces]
    rates = {
        "error rate": round(100 * sum(bool(t["error"]) for t in traces) / len(traces)),
        "old page used": fail_rate("page_is_current", traces, feedback),
        "thumbs down": fail_rate("customer_thumbs", traces, feedback),
    }
    print("  Is it up and fast?")
    print(f"    requests            {len(traces)}")
    print(f"    latency P50 / P95   {percentile(times, 50)} ms / {percentile(times, 95)} ms")
    print(f"    tokens per request  {round(sum(t['tokens'] for t in traces) / len(traces))}")
    print(f"    error rate          {rates['error rate']}%")
    print("  Are the answers good?")
    for name in ("old page used", "thumbs down"):
        print(f"    {name:<20}{'no scores yet' if rates[name] is None else str(rates[name]) + '%'}")
    alerts = [f"  ALERT: {n} is {rates[n]}%, limit is {limit}%" for n, limit in LIMITS.items() if (rates[n] or 0) > limit]
    print("\n".join(alerts) or "  No alerts.")
    print()


if __name__ == "__main__":
    all_traces, all_feedback = load(TRACES), load(FEEDBACK)
    if not all_traces:
        raise SystemExit("No traces yet. Run step6a_send_traffic.py first.")
    for version in ("old", "fixed"):
        group = [t for t in all_traces if t["version"] == version]
        if group:
            print(f"{version.upper()} SEARCH")
            report(group, all_feedback)

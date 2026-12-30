def markdown(report):
    match = report.match
    source = {
        "demo": "Synthetic match · simulated recommendations",
        "local": "Synthetic match · local model",
        "live": "Cricbuzz · local model",
    }[report.mode]
    lines = [
        "# " + " vs ".join(match.teams),
        "",
        f"{match.format} · {match.date} · {match.venue}",
        "",
        match.status,
        "",
        f"{source} · {report.objective} · {report.status}",
        "",
        report.plan_note,
    ]
    if report.question:
        lines.extend(["", "Question: " + report.question])
    lines.extend(["", "## Scorecard evidence", ""])
    lines.extend(f"- **{k}** — {v}" for k, v in report.facts.items())
    for row in reversed(report.results):
        lines.extend(["", f"## {row.agent} · {row.status}", ""])
        if row.insight:
            lines.extend([row.insight.advice, "", "Evidence: " + ", ".join(row.insight.references)])
        else:
            lines.append(row.note)
    lines.extend(
        [
            "",
            "## Limitations",
            "",
            "One scorecard cannot establish fitness, availability or long-term form. Check recommendations against the recorded figures.",
        ]
    )
    return "\n".join(lines) + "\n"

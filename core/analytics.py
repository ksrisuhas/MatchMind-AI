"""Use six legal balls per over. Missing inputs stay unknown."""


def balls(overs):
    if overs is None:
        return None
    whole, _, part = str(overs).partition(".")
    if not whole.isdecimal() or (part and part not in "012345") or len(part) > 1:
        raise ValueError("Invalid overs")
    return int(whole) * 6 + int(part or 0)


def rate(value, denominator, scale=1):
    return None if value is None or not denominator else round(value * scale / denominator, 2)


def batting(inn):
    rows = []
    for p in inn.batting:
        boundaries = None if p.fours is None or p.sixes is None else 4 * p.fours + 6 * p.sixes
        rows.append(
            {
                "Batter": p.name or "Unknown",
                "Runs": p.runs,
                "Balls": p.balls,
                "4s": p.fours,
                "6s": p.sixes,
                "SR": rate(p.runs, p.balls, 100),
                "Boundary runs": boundaries,
                "Team %": rate(p.runs, inn.runs, 100),
                "Dismissal": p.out,
            }
        )
    return rows


def bowling(inn):
    return [
        {
            "Bowler": p.name or "Unknown",
            "Overs": p.overs,
            "Runs": p.runs,
            "Wickets": p.wickets,
            "Maidens": p.maidens,
            "Economy": rate(p.runs, balls(p.overs), 6),
            "Average": rate(p.runs, p.wickets),
        }
        for p in inn.bowling
    ]


def display(value):
    return "—" if value is None else str(value)


def score(inn):
    return f"{display(inn.runs)}/{display(inn.wickets)}"


def leaders(players, key):
    ranked = [p for p in players if p.name and getattr(p, key) is not None]
    best = max((getattr(p, key) for p in ranked), default=None)
    return [p for p in ranked if getattr(p, key) == best]


def evidence(match):
    """Produce stable references to measured facts, including ties across all rows."""
    facts = {}
    for i, inn in enumerate(match.innings, 1):
        prefix = f"I{i}"
        team = inn.team or f"Innings {i}"
        if inn.runs is not None:
            facts[prefix + "T"] = f"{team} scored {score(inn)} ({display(inn.overs)} overs)."
        for j, p in enumerate(leaders(inn.batting, "runs"), 1):
            facts[f"{prefix}B{j}"] = (
                f"{team} · {p.name} led the batting with {p.runs} runs from {display(p.balls)} balls."
            )
        for j, p in enumerate(leaders(inn.bowling, "wickets"), 1):
            if p.wickets:
                facts[f"{prefix}W{j}"] = (
                    f"Against {team}, {p.name} took {p.wickets} wickets for {display(p.runs)} runs."
                )
        spells = [p for p in inn.bowling if p.name and balls(p.overs)]
        if spells:
            longest = max(spells, key=lambda p: balls(p.overs))
            facts[prefix + "L"] = (
                f"Against {team}, {longest.name} bowled {longest.overs} overs, a team high for this innings."
            )
    return facts
